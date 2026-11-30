
import os

import httpx
from fastapi import Depends, FastAPI, HTTPException, Path
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
from sqlalchemy.exc import IntegrityError

from app.autenticacion import requerir_roles, validar_rol
from app.compras import SolicitudCompra
from app.eventos import CrearEvento
from app.http_logging import install_http_request_logging
from app.usuarios import InicioSesion, Usuario, UsuarioAdministrado
from app.seguridad import (
    verificar_contrasena,
    generar_hash,
    generar_token,
    verificar_token
)
from .database import buscar_usuario_por_email, guardar_usuario


app = FastAPI(
    title="Ticketera Virtual - API Gateway",
    version="1.0.0"
)
install_http_request_logging(app, "gateway")

autenticacion_bearer = HTTPBearer()

CATALOGO_URL = os.getenv(
    "CATALOGO_URL",
    "http://127.0.0.1:8002"
).rstrip("/")
VENTAS_URL = os.getenv(
    "VENTAS_URL",
    "http://127.0.0.1:8003"
).rstrip("/")


@app.get("/")
def inicio():
    return {"mensaje": "Bienvenido al sistema de ticketera"}


def _guardar_usuario(nombre, email, rol, contrasena):
    try:
        guardar_usuario(
            nombre,
            email,
            rol,
            generar_hash(contrasena),
        )
    except IntegrityError as error:
        raise HTTPException(
            status_code=409,
            detail="El correo electrónico ya está registrado",
        ) from error


def _solicitar_servicio(metodo, url, token, json_body=None):
    try:
        with httpx.Client(timeout=5.0) as cliente:
            return cliente.request(
                metodo,
                url,
                headers={"Authorization": f"Bearer {token}"},
                json=json_body,
            )
    except httpx.TimeoutException as error:
        raise HTTPException(
            status_code=504,
            detail="Un servicio interno tardó demasiado en responder",
        ) from error
    except httpx.RequestError as error:
        raise HTTPException(
            status_code=503,
            detail="Un servicio interno no está disponible",
        ) from error


def _validar_respuesta_servicio(respuesta, servicio, estados_aceptados):
    if respuesta.status_code in estados_aceptados:
        return

    try:
        contenido = respuesta.json()
    except ValueError:
        contenido = None

    detalle = (
        contenido.get("detail")
        if isinstance(contenido, dict)
        else None
    )
    if detalle is None:
        detalle = f"El servicio de {servicio} no confirmó la operación"

    if respuesta.status_code >= 500:
        status_code = (
            respuesta.status_code
            if respuesta.status_code in (503, 504)
            else 503
        )
    elif 400 <= respuesta.status_code < 500:
        status_code = respuesta.status_code
    else:
        status_code = 502

    raise HTTPException(status_code=status_code, detail=detalle)


def _leer_respuesta_json(respuesta, servicio):
    try:
        contenido = respuesta.json()
    except ValueError as error:
        raise HTTPException(
            status_code=502,
            detail=f"El servicio de {servicio} devolvió una respuesta inválida",
        ) from error

    if not isinstance(contenido, dict):
        raise HTTPException(
            status_code=502,
            detail=f"El servicio de {servicio} devolvió una respuesta inválida",
        )
    return contenido


def _compensar_borrador(evento_id, token):
    try:
        respuesta = _solicitar_servicio(
            "DELETE",
            f"{CATALOGO_URL}/interno/eventos/{evento_id}/borrador",
            token,
        )
    except HTTPException:
        return False

    return respuesta.status_code == 204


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


@app.post("/usuarios", status_code=201)
def registrar_usuario(usuario: Usuario):
    _guardar_usuario(
        usuario.nombre,
        usuario.email,
        "cliente",
        usuario.contrasena,
    )

    return {
        "mensaje": "Usuario guardado correctamente",
        "nombre": usuario.nombre,
        "email": usuario.email,
        "rol": "cliente",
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


@app.post("/administrador/usuarios", status_code=201)
def crear_usuario_administrado(
    usuario: UsuarioAdministrado,
    administrador=Depends(requerir_roles("administrador")),
):
    rol = usuario.rol.value
    _guardar_usuario(
        usuario.nombre,
        usuario.email,
        rol,
        usuario.contrasena,
    )

    return {
        "mensaje": "Usuario creado por administrador",
        "nombre": usuario.nombre,
        "email": usuario.email,
        "rol": rol,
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
        "mensaje": "Acceso autorizado para administrador",
        "usuario": datos["sub"],
        "rol": datos["rol"],
    }


# Consultar eventos a través del servicio de Catálogo
@app.get("/eventos")
def listar_eventos():

    try:
        with httpx.Client(timeout=5.0) as cliente:
            respuesta = cliente.get(
                f"{CATALOGO_URL}/eventos"
            )

        respuesta.raise_for_status()
        return respuesta.json()

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="El servicio de Catálogo tardó demasiado en responder"
        )

    except httpx.HTTPStatusError:
        raise HTTPException(
            status_code=503,
            detail="El servicio de Catálogo devolvió un error"
        )

    except (httpx.RequestError, ValueError):
        raise HTTPException(
            status_code=503,
            detail="El servicio de Catálogo no está disponible"
        )


@app.post("/eventos", status_code=201)
def crear_evento(
    evento: CrearEvento,
    usuario=Depends(requerir_roles("event_owner")),
    credenciales: HTTPAuthorizationCredentials = Depends(
        autenticacion_bearer
    ),
):
    asientos = [nombre.strip() for nombre in evento.asientos or []]
    zonas = [
        {
            "nombre": zona.nombre.strip(),
            "capacidad": zona.capacidad,
        }
        for zona in evento.zonas or []
    ]
    nombres_zonas = [zona["nombre"] for zona in zonas]

    if any(not nombre for nombre in asientos):
        raise HTTPException(
            status_code=422,
            detail="Los nombres de asiento no pueden estar vacíos",
        )
    if len(asientos) != len(set(asientos)):
        raise HTTPException(
            status_code=422,
            detail="No se permiten asientos duplicados",
        )
    if any(not nombre for nombre in nombres_zonas):
        raise HTTPException(
            status_code=422,
            detail="Los nombres de zona no pueden estar vacíos",
        )
    if len(nombres_zonas) != len(set(nombres_zonas)):
        raise HTTPException(
            status_code=422,
            detail="No se permiten zonas duplicadas",
        )

    token = credenciales.credentials
    respuesta_catalogo = _solicitar_servicio(
        "POST",
        f"{CATALOGO_URL}/eventos",
        token,
        jsonable_encoder(evento, exclude={"asientos", "zonas"}),
    )
    _validar_respuesta_servicio(
        respuesta_catalogo,
        "Catálogo",
        (201,),
    )
    evento_creado = _leer_respuesta_json(respuesta_catalogo, "Catálogo")
    evento_id = evento_creado.get("id")
    if (
        type(evento_id) is not int
        or evento_id <= 0
        or evento_creado.get("nombre") != evento.nombre
        or evento_creado.get("estado") != "borrador"
    ):
        raise HTTPException(
            status_code=502,
            detail="Catálogo devolvió un borrador de evento inválido",
        )

    if asientos or zonas:
        try:
            respuesta_ventas = _solicitar_servicio(
                "POST",
                f"{VENTAS_URL}/interno/eventos/{evento_id}/inventario",
                token,
                {"asientos": asientos, "zonas": zonas},
            )
            _validar_respuesta_servicio(
                respuesta_ventas,
                "Ventas",
                (200, 201),
            )
            inventario_registrado = _leer_respuesta_json(
                respuesta_ventas,
                "Ventas",
            )
            if inventario_registrado.get("evento_id") != evento_id:
                raise HTTPException(
                    status_code=502,
                    detail="Ventas no confirmó el inventario del evento solicitado",
                )
        except HTTPException as error:
            compensado = _compensar_borrador(evento_id, token)
            estado_borrador = (
                "el borrador fue compensado"
                if compensado
                else f"el evento {evento_id} permanece sin publicar"
            )
            raise HTTPException(
                status_code=error.status_code,
                detail=f"{error.detail}; {estado_borrador}",
            ) from error

    return JSONResponse(status_code=201, content=evento_creado)


@app.patch("/eventos/{evento_id}/publicar")
def publicar_evento(
        evento_id: int = Path(gt=0),
        usuario=Depends(requerir_roles("event_owner")),
        credenciales: HTTPAuthorizationCredentials = Depends(
            autenticacion_bearer
        ),
):
        respuesta = _solicitar_servicio(
            "PATCH",
            f"{CATALOGO_URL}/eventos/{evento_id}/publicar",
            credenciales.credentials,
        )
        _validar_respuesta_servicio(
            respuesta,
            "Catálogo",
            (200,),
        )
        return JSONResponse(
            status_code=respuesta.status_code,
            content=_leer_respuesta_json(respuesta, "Catálogo"),
        )


@app.post(
    "/compras",
    status_code=201,
    dependencies=[Depends(requerir_roles("cliente"))],
)
def comprar_entrada(
    solicitud: SolicitudCompra,
    credenciales: HTTPAuthorizationCredentials = Depends(
        autenticacion_bearer
    ),
):
    try:
        with httpx.Client(timeout=5.0) as cliente:
            respuesta = cliente.post(
                f"{VENTAS_URL.rstrip('/')}/compras",
                headers={
                    "Authorization": f"Bearer {credenciales.credentials}"
                },
                json=solicitud.model_dump(exclude_unset=True),
            )
    except httpx.TimeoutException as error:
        raise HTTPException(
            status_code=504,
            detail="El servicio de Ventas tardó demasiado en responder"
        ) from error
    except httpx.RequestError as error:
        raise HTTPException(
            status_code=503,
            detail="El servicio de Ventas no está disponible"
        ) from error

    try:
        contenido = respuesta.json()
    except ValueError as error:
        raise HTTPException(
            status_code=503,
            detail="El servicio de Ventas devolvió una respuesta inválida"
        ) from error

    if respuesta.status_code >= 500 and respuesta.status_code not in (503, 504):
        raise HTTPException(
            status_code=503,
            detail="El servicio de Ventas devolvió un error"
        )

    return JSONResponse(
        status_code=respuesta.status_code,
        content=contenido,
    )
