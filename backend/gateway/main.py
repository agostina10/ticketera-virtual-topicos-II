
import os

import httpx
from fastapi import FastAPI, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import JSONResponse

from app.autenticacion import requerir_roles, validar_rol
from app.compras import SolicitudCompra
from app.usuarios import InicioSesion
from app.seguridad import (
    verificar_contrasena,
    generar_token,
    verificar_token
)
from .database import buscar_usuario_por_email


app = FastAPI(
    title="Ticketera Virtual - API Gateway",
    version="1.0.0"
)

autenticacion_bearer = HTTPBearer()

CATALOGO_URL = os.getenv(
    "CATALOGO_URL",
    "http://127.0.0.1:8002"
)
VENTAS_URL = os.getenv(
    "VENTAS_URL",
    "http://127.0.0.1:8003"
).rstrip("/")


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
