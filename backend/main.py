


import sqlite3

from fastapi import FastAPI, HTTPException

from app.autenticacion import validar_rol
from app.usuarios import Usuario, InicioSesion
from app.database import (
    crear_tabla_usuarios,
    guardar_usuario,
    buscar_usuario_por_email
)
from app.seguridad import (
    generar_hash,
    verificar_contrasena,
    generar_token
)


app = FastAPI(title="Sistema de Ticketera Virtual")


# Crear la tabla de usuarios
crear_tabla_usuarios()


# Página de inicio
@app.get("/")
def inicio():
    return {"mensaje": "Bienvenido al sistema de ticketera"}


# Validar roles de usuario
@app.get("/validar-rol/{rol}")
def verificar_rol(rol: str):
    return {"resultado": validar_rol(rol)}


# Registrar usuarios
@app.post("/usuarios", status_code=201)
def crear_usuario(usuario: Usuario):

    # Proteger la contraseña antes de guardarla
    contrasena_hash = generar_hash(usuario.contrasena)

    try:
        guardar_usuario(
            usuario.nombre,
            usuario.email,
            usuario.rol.value,
            contrasena_hash
        )

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="El correo electrónico ya está registrado"
        )

    # No devolver la contraseña ni su hash
    return {
        "mensaje": "Usuario guardado correctamente",
        "nombre": usuario.nombre,
        "email": usuario.email,
        "rol": usuario.rol
    }


# Inicio de sesión
@app.post("/login")
def iniciar_sesion(datos: InicioSesion):

    usuario = buscar_usuario_por_email(datos.email)

    if usuario is None:
        raise HTTPException(
            status_code=401,
            detail="Credenciales incorrectas"
        )

    id_usuario, nombre, email, rol, contrasena_hash = usuario

    if not contrasena_hash or not verificar_contrasena(
        datos.contrasena, contrasena_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Credenciales incorrectas"
        )

    # Generar token JWT
    token = generar_token(id_usuario, rol)

    return {
        "mensaje": "Inicio de sesión correcto",
        "access_token": token,
        "token_type": "bearer",
        "usuario": {
            "id": id_usuario,
            "nombre": nombre,
            "email": email,
            "rol": rol
        }
    }
