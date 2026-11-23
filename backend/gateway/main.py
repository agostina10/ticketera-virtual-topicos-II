
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from app.autenticacion import validar_rol
from app.usuarios import InicioSesion
from app.database import buscar_usuario_por_email
from app.seguridad import (
    verificar_contrasena,
    generar_token,
    verificar_token
)


app = FastAPI(
    title="Ticketera Virtual - API Gateway",
    version="1.0.0"
)

autenticacion_bearer = HTTPBearer()


# Verificar que el Gateway esté funcionando
@app.get("/health")
def verificar_estado():
    return {
        "servicio": "api-gateway",
        "estado": "activo"
    }


# Validación básica de roles
@app.get("/validar-rol/{rol}")
def verificar_rol(rol: str):
    return {
        "resultado": validar_rol(rol)
    }


# Inicio de sesión y generación de JWT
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
        datos.contrasena,
        contrasena_hash
    ):
        raise HTTPException(
            status_code=401,
            detail="Credenciales incorrectas"
        )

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


# Ruta protegida: solo administradores
@app.get("/administrador")
def acceso_administrador(
    credenciales: HTTPAuthorizationCredentials = Depends(
        autenticacion_bearer
    )
):
    datos = verificar_token(credenciales.credentials)

    if datos["rol"] != "administrador":
        raise HTTPException(
            status_code=403,
            detail="No tiene permisos de administrador"
        )

    return {
        "mensaje": "Acceso autorizado para administrador"
    }
