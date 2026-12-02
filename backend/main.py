
from fastapi import FastAPI, HTTPException, Depends, Response
from sqlalchemy.exc import IntegrityError

from app.autenticacion import validar_rol, requerir_roles
from app.usuarios import Usuario, UsuarioAdministrado, InicioSesion
from app.eventos import CrearEvento
from app.compras import SolicitudCompra

from app.database import (
    crear_tabla_usuarios,
    guardar_usuario,
    buscar_usuario_por_email,
    crear_tabla_eventos,
    guardar_evento,
    publicar_evento,
    consultar_eventos_publicados,
    crear_tablas_compra,
    registrar_inventario_evento,
    eliminar_evento,
    EventoSinInventarioError,
    procesar_compra
)

from app.seguridad import (
    generar_hash,
    verificar_contrasena,
    generar_token
)


app = FastAPI(title="Sistema de Ticketera Virtual")



crear_tabla_usuarios()
crear_tabla_eventos()
crear_tablas_compra()



@app.get("/")
def inicio():
    return {"mensaje": "Bienvenido al sistema de ticketera"}


@app.get("/validar-rol/{rol}")
def verificar_rol(rol: str):
    return {"resultado": validar_rol(rol)}




@app.post("/usuarios", status_code=201)
def crear_usuario(usuario: Usuario):

    contrasena_hash = generar_hash(usuario.contrasena)

    try:
        guardar_usuario(
            usuario.nombre,
            usuario.email,
            "cliente",
            contrasena_hash
        )

    except IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="Este correo electrónico ya está registrado. Si no recordás tu contraseña, hacé clic en Olvidé mi contraseña"
        )

    return {
        "mensaje": "Usuario guardado correctamente",
        "nombre": usuario.nombre,
        "email": usuario.email,
        "rol": "cliente"
    }



@app.post("/login")
def iniciar_sesion(datos: InicioSesion):
    usuario = buscar_usuario_por_email(str(datos.email).strip().lower())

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




@app.get("/administrador")
def acceso_administrador(
    usuario=Depends(requerir_roles("administrador"))
):
    return {
        "mensaje": "Acceso autorizado para administrador",
        "usuario": usuario["sub"],
        "rol": usuario["rol"]
    }


@app.post("/administrador/usuarios", status_code=201)
def crear_usuario_administrado(
    usuario: UsuarioAdministrado,
    administrador=Depends(requerir_roles("administrador"))
):

    contrasena_hash = generar_hash(usuario.contrasena)

    try:
        guardar_usuario(
            usuario.nombre,
            usuario.email,
            usuario.rol.value,
            contrasena_hash
        )

    except IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="El correo electrónico ya está registrado"
        )

    return {
        "mensaje": "Usuario creado por administrador",
        "nombre": usuario.nombre,
        "email": usuario.email,
        "rol": usuario.rol
    }




@app.post("/eventos", status_code=201)
def crear_evento(
    evento: CrearEvento,
    usuario=Depends(requerir_roles("event_owner"))
):

    nombres_asientos = []

    for nombre in evento.asientos or []:

        nombre_normalizado = nombre.strip()

        if not nombre_normalizado:
            raise HTTPException(
                status_code=422,
                detail="Los nombres de asiento no pueden estar vacios"
            )

        if nombre_normalizado in nombres_asientos:
            raise HTTPException(
                status_code=422,
                detail="No se permiten asientos duplicados"
            )

        nombres_asientos.append(nombre_normalizado)

    nombres_zonas = []

    for zona in evento.zonas or []:

        nombre_normalizado = zona.nombre.strip()

        if not nombre_normalizado:
            raise HTTPException(
                status_code=422,
                detail="Los nombres de zona no pueden estar vacios"
            )

        if nombre_normalizado in nombres_zonas:
            raise HTTPException(
                status_code=422,
                detail="No se permiten zonas duplicadas"
            )

        nombres_zonas.append(nombre_normalizado)

    evento_id = guardar_evento(
        evento.nombre,
        evento.descripcion,
        evento.fecha.isoformat(),
        evento.lugar,
        int(usuario["sub"])
    )

    try:
        registrar_inventario_evento(
            evento_id,
            evento.asientos,
            evento.zonas
        )

    except (IntegrityError, ValueError) as error:

        eliminar_evento(evento_id)

        raise HTTPException(
            status_code=422,
            detail=str(error)
        )

    return {
        "mensaje": "Evento creado correctamente",
        "id": evento_id,
        "nombre": evento.nombre,
        "estado": "borrador"
    }




@app.patch("/eventos/{evento_id}/publicar")
def publicar_evento_endpoint(
    evento_id: int,
    usuario=Depends(requerir_roles("event_owner"))
):

    try:
        publicado = publicar_evento(
            evento_id,
            int(usuario["sub"])
        )

    except EventoSinInventarioError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    if not publicado:
        raise HTTPException(
            status_code=404,
            detail="Evento no encontrado, no pertenece al organizador o ya está publicado"
        )

    return {
        "mensaje": "Evento publicado correctamente",
        "id": evento_id,
        "estado": "publicado"
    }




@app.get("/eventos")
def listar_eventos():

    eventos = consultar_eventos_publicados()

    return {
        "total": len(eventos),
        "eventos": eventos
    }




@app.post("/compras", status_code=201)
def comprar_entrada(
    response: Response,
    solicitud: SolicitudCompra,
    usuario=Depends(requerir_roles("cliente"))
):

    try:
        estado, compra = procesar_compra(
            int(usuario["sub"]),
            solicitud.operation_id,
            solicitud.evento_id,
            solicitud.asiento_id,
            solicitud.zona_id
        )

    except LookupError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    except ValueError as error:
        raise HTTPException(
            status_code=409,
            detail=str(error)
        )

    if estado == "idempotente":

        response.status_code = 200

        return {
            "mensaje": "Compra existente devuelta",
            "compra": compra
        }

    return {
        "mensaje": "Compra registrada correctamente",
        "compra": compra
    }
