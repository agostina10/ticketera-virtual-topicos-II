import re
import time
import json
import logging
import os
import httpx

from urllib.parse import quote

from fastapi import (
    File,
    UploadFile,
    Response,
    Depends,
    FastAPI,
    HTTPException,
    Path,
    Query,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.encoders import jsonable_encoder

from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.exc import IntegrityError

from .chatbot import router as chatbot_router

from app.autenticacion import requerir_roles, validar_rol
from app.compras import SolicitudCompraAgrupada
from app.devoluciones import DecisionDevolucion, SolicitudDevolucion
from app.eventos import ActualizarEvento, CrearEvento
from app.http_logging import install_http_request_logging

from app.usuarios import (
    InicioSesion,
    RolUsuario,
    Usuario,
    UsuarioAdministrado,
    es_email_institucional,
    validar_rol_para_email,
)

from app.seguridad import (
    verificar_contrasena,
    generar_hash,
    generar_token,
    verificar_token,
)

from .database import (
    actualizar_rol_usuario,
    actualizar_estado_usuario,
    buscar_usuario_por_email,
    buscar_usuario_por_id,
    consumir_token_recuperacion,
    crear_token_recuperacion,
    listar_usuarios,
    eliminar_usuario_sin_referencias,
    guardar_usuario,
)

from .recommendations import (
    invalidar_cache_por_cambio_evento,
    invalidar_recomendaciones_cliente,
    recomponer_recomendaciones_cacheadas,
)

from .recommendation_cache import (
    CATALOGO_TTL_SECONDS,
    RECOMENDACIONES_TTL_SECONDS,
)


logger = logging.getLogger("uvicorn.error").getChild("gateway")


app = FastAPI(
    title="Ticketera Virtual - API Gateway",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1",
        "http://localhost",
        "http://127.0.0.1:5500",
        "http://localhost:5500",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

install_http_request_logging(app, "gateway")
app.include_router(chatbot_router)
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
            str(email).strip().lower(),
            rol,
            generar_hash(contrasena),
        )
    except IntegrityError as error:
        raise HTTPException(
            status_code=409,
            detail="Este correo electrónico ya está registrado. Si no recordás tu contraseña, hacé clic en Olvidé mi contraseña",
        ) from error


def _solicitar_servicio(metodo, url, token, json_body=None):
    try:
        headers = {}
        if token:
            headers["Authorization"] = f"Bearer {token}"

        with httpx.Client(timeout=5.0) as cliente:
            return cliente.request(
                metodo,
                url,
                headers=headers,
                json=json_body,
            )
    except httpx.TimeoutException as error:
        print(f"[GATEWAY] Timeout comunicando con {url}: {error!r}")
        raise HTTPException(
            status_code=504,
            detail="Un servicio interno tardó demasiado en responder",
        ) from error
    except httpx.RequestError as error:
        print(f"[GATEWAY] Error conectando con {url}: {error!r}")
        raise HTTPException(
            status_code=503,
            detail="Un servicio interno no está disponible",
        ) from error

# def _solicitar_servicio(metodo, url, token, json_body=None):
#     try:
#         with httpx.Client(timeout=5.0) as cliente:
#             return cliente.request(
#                 metodo,
#                 url,
#                 headers={"Authorization": f"Bearer {token}"},
#                 json=json_body,
#             )
#     except httpx.TimeoutException as error:
#         raise HTTPException(
#             status_code=504,
#             detail="Un servicio interno tardó demasiado en responder",
#         ) from error
#     except httpx.RequestError as error:
#         raise HTTPException(
#             status_code=503,
#             detail="Un servicio interno no está disponible",
#         ) from error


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
    usuario.email = usuario.email.strip().lower()
    if es_email_institucional(usuario.email):
        raise HTTPException(
            status_code=403,
            detail=(
                "Los correos institucionales deben solicitar el alta a un "
                "administrador"
            ),
        )

    rol = RolUsuario.CLIENTE.value
    _guardar_usuario(
        usuario.nombre,
        usuario.email,
        rol,
        usuario.contrasena,
    )
    return {
        "mensaje": "Cuenta creada correctamente. Iniciá sesión para continuar",
        "nombre": usuario.nombre,
        "email": usuario.email,
        "rol": rol,
    }


@app.get("/perfil")
def consultar_perfil(usuario=Depends(requerir_roles("administrador", "event_owner", "cliente"))):
    for cuenta in listar_usuarios():
        if int(cuenta["id"]) == int(usuario["sub"]):
            return {"usuario": {campo: cuenta[campo] for campo in ("id", "nombre", "email", "rol")}}
    raise HTTPException(status_code=404, detail="Usuario no encontrado")


# Inicio de sesión y generación de JWT
@app.post("/login")
def iniciar_sesion(datos: InicioSesion):
    usuario = buscar_usuario_por_email(str(datos.email).strip().lower())

    if usuario is None:
        logger.warning(
            "Inicio de sesión rechazado: usuario inexistente"
        )
        raise HTTPException(
            status_code=401,
            detail="Credenciales incorrectas"
        )

    id_usuario, nombre, email, rol, contrasena_hash, activo = usuario

    if not contrasena_hash or not verificar_contrasena(
        datos.contrasena,
        contrasena_hash
    ):
        logger.warning(
            "Inicio de sesión rechazado: credenciales incorrectas usuario_id=%s",
            id_usuario,
        )
        raise HTTPException(
            status_code=401,
            detail="Credenciales incorrectas"
        )

    if not activo:
        logger.warning(
            "Inicio de sesión rechazado: cuenta desactivada usuario_id=%s",
            id_usuario,
        )
        raise HTTPException(
            status_code=403,
            detail="La cuenta está desactivada"
        )

    token = generar_token(id_usuario, rol)

    logger.info(
        "Inicio de sesión exitoso: usuario_id=%s rol=%s",
        id_usuario,
        rol,
    )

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
class SolicitudRecuperacion(BaseModel):
    email: EmailStr


class RestablecerContrasena(BaseModel):
    token: str = Field(min_length=20)
    contrasena: str = Field(min_length=8)
    confirmar_contrasena: str

    def validar(self):
        if self.contrasena != self.confirmar_contrasena:
            raise HTTPException(status_code=422, detail="Las contraseñas no coinciden")
        return True


@app.post("/password-recovery/request")
def solicitar_recuperacion(datos: SolicitudRecuperacion):
    token = crear_token_recuperacion(str(datos.email))
    respuesta = {
        "mensaje": "Si la cuenta existe, recibirás instrucciones de recuperación."
    }
    if os.getenv("ENVIRONMENT") == "development" and token:
        respuesta["dev_token"] = token
    return respuesta


@app.post("/password-recovery/reset")
def restablecer_contrasena(datos: RestablecerContrasena):
    if datos.contrasena != datos.confirmar_contrasena:
        raise HTTPException(status_code=422, detail="Las contraseñas no coinciden")
    if not any(letra.isalpha() for letra in datos.contrasena) or not any(letra.isdigit() for letra in datos.contrasena):
        raise HTTPException(status_code=422, detail="La contraseña debe incluir letras y números")

    consumido = consumir_token_recuperacion(
        datos.token,
        generar_hash(datos.contrasena),
    )
    if not consumido:
        raise HTTPException(status_code=400, detail="El token es inválido, venció o ya fue utilizado")
    return {"mensaje": "Contraseña restablecida correctamente"}


@app.post("/logout")
def cerrar_sesion(usuario=Depends(requerir_roles("administrador", "event_owner", "cliente"))):
    return {"mensaje": "Sesión cerrada correctamente"}


@app.post("/administrador/usuarios", status_code=201)
def crear_usuario_administrado(
    usuario: UsuarioAdministrado,
    administrador=Depends(requerir_roles("administrador")),
):
    try:
        validar_rol_para_email(usuario.email, usuario.rol)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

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


class ActualizacionRolUsuario(BaseModel):
    rol: RolUsuario


class ActualizacionEstadoUsuario(BaseModel):
    activo: bool


class ConfiguracionColaEvento(BaseModel):
    habilitada: bool
    capacidad_simultanea: int = Field(default=1, gt=0, le=100)
    maximo_pendientes: int = Field(default=100, gt=0, le=10_000)
    duracion_turno_segundos: int = Field(default=600, ge=60, le=3_600)


class IngresoColaEvento(BaseModel):
    operation_id: str = Field(min_length=1)


@app.get(
    "/administrador/usuarios",
    dependencies=[Depends(requerir_roles("administrador"))],
)
def obtener_usuarios_administrados(
):
    return {"usuarios": listar_usuarios()}


@app.patch("/administrador/usuarios/{usuario_id}/rol")
def cambiar_rol_usuario_administrado(
    actualizacion: ActualizacionRolUsuario,
    usuario_id: int = Path(gt=0),
    administrador=Depends(requerir_roles("administrador")),
):
    usuario_existente = buscar_usuario_por_id(usuario_id)
    if usuario_existente is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")

    try:
        validar_rol_para_email(
            usuario_existente[2],
            actualizacion.rol,
            permitir_cliente_institucional=(
                actualizacion.rol == RolUsuario.CLIENTE
            ),
        )
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    try:
        usuario = actualizar_rol_usuario(
            usuario_id,
            actualizacion.rol.value,
            int(administrador["sub"]),
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error

    if usuario is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return {"usuario": usuario}


@app.patch("/administrador/usuarios/{usuario_id}/estado")
def cambiar_estado_usuario_administrado(
    actualizacion: ActualizacionEstadoUsuario,
    usuario_id: int = Path(gt=0),
    administrador=Depends(requerir_roles("administrador")),
):
    try:
        usuario = actualizar_estado_usuario(
            usuario_id,
            actualizacion.activo,
            int(administrador["sub"]),
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    if usuario is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return {
        "mensaje": (
            "Usuario activado correctamente"
            if usuario["activo"] else "Usuario desactivado correctamente"
        ),
        "usuario": usuario,
    }


def _consultar_referencias_usuario(usuario_id, token):
    servicios = (
        ("Catálogo", f"{CATALOGO_URL}/interno/usuarios/{usuario_id}/referencias"),
        ("Ventas", f"{VENTAS_URL}/interno/usuarios/{usuario_id}/referencias"),
    )
    referencias = {}
    for nombre, url in servicios:
        respuesta = _solicitar_servicio("GET", url, token)
        _validar_respuesta_servicio(respuesta, nombre, (200,))
        contenido = _leer_respuesta_json(respuesta, nombre)
        cantidad = contenido.get("referencias")
        if not isinstance(cantidad, int) or isinstance(cantidad, bool) or cantidad < 0:
            raise HTTPException(
                status_code=502,
                detail=f"El servicio de {nombre} no confirmó referencias válidas",
            )
        referencias[nombre.lower()] = cantidad
    return referencias


@app.get("/administrador/usuarios/{usuario_id}/compras")
def obtener_compras_usuario_administrado(
    usuario_id: int = Path(gt=0),
    administrador=Depends(requerir_roles("administrador")),
    credenciales: HTTPAuthorizationCredentials = Depends(autenticacion_bearer),
):
    if buscar_usuario_por_id(usuario_id) is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    respuesta = _solicitar_servicio(
        "GET",
        f"{VENTAS_URL}/interno/usuarios/{usuario_id}/compras",
        credenciales.credentials,
    )
    _validar_respuesta_servicio(respuesta, "Ventas", (200,))
    contenido = _leer_respuesta_json(respuesta, "Ventas")
    compras = contenido.get("compras")
    if not isinstance(compras, list):
        raise HTTPException(
            status_code=502,
            detail="El servicio de Ventas devolvió un historial inválido",
        )
    return {"usuario_id": usuario_id, "compras": compras}


@app.delete("/administrador/usuarios/{usuario_id}", status_code=204)
def eliminar_usuario_administrado(
    usuario_id: int = Path(gt=0),
    administrador=Depends(requerir_roles("administrador")),
    credenciales: HTTPAuthorizationCredentials = Depends(autenticacion_bearer),
):
    if buscar_usuario_por_id(usuario_id) is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    referencias = _consultar_referencias_usuario(
        usuario_id,
        credenciales.credentials,
    )
    if any(referencias.values()):
        raise HTTPException(
            status_code=409,
            detail=(
                "El usuario tiene compras o eventos asociados y solo puede "
                "desactivarse"
            ),
        )
    try:
        eliminado = eliminar_usuario_sin_referencias(
            usuario_id,
            int(administrador["sub"]),
        )
    except ValueError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    if eliminado is None:
        raise HTTPException(status_code=404, detail="Usuario no encontrado")
    return Response(status_code=204)


@app.get(
    "/administrador/eventos",
    dependencies=[Depends(requerir_roles("administrador"))],
)
def obtener_eventos_administrados(
    credenciales: HTTPAuthorizationCredentials = Depends(
        autenticacion_bearer
    ),
):
    respuesta = _solicitar_servicio(
        "GET",
        f"{CATALOGO_URL}/administrador/eventos",
        credenciales.credentials,
    )
    _validar_respuesta_servicio(respuesta, "Catálogo", (200,))
    return _leer_respuesta_json(respuesta, "Catálogo")


@app.patch(
    "/administrador/eventos/{evento_id}",
    dependencies=[Depends(requerir_roles("administrador"))],
)
def actualizar_evento_administrado(
    actualizacion: ActualizarEvento,
    evento_id: int = Path(gt=0),
    credenciales: HTTPAuthorizationCredentials = Depends(
        autenticacion_bearer
    ),
):
    respuesta = _solicitar_servicio(
        "PATCH",
        f"{CATALOGO_URL}/administrador/eventos/{evento_id}",
        credenciales.credentials,
        jsonable_encoder(actualizacion, exclude_unset=True),
    )
    _validar_respuesta_servicio(respuesta, "Catálogo", (200,))
    contenido = _leer_respuesta_json(respuesta, "Catálogo")
    invalidar_cache_por_cambio_evento()
    return contenido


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
def listar_eventos(
    nombre: str | None = None,
    ciudad: str | None = None,
    categoria: str | None = None,
    fecha: str | None = None,
):

    try:
        with httpx.Client(timeout=5.0) as cliente:
            filtros = {
                "nombre": nombre,
                "ciudad": ciudad,
                "categoria": categoria,
                "fecha": fecha,
            }
            filtros = {clave: valor for clave, valor in filtros.items() if valor}
            if filtros:
                respuesta = cliente.get(
                    f"{CATALOGO_URL}/eventos",
                    params=filtros,
                )
            else:
                respuesta = cliente.get(f"{CATALOGO_URL}/eventos")

        respuesta.raise_for_status()
        contenido = respuesta.json()
        if not isinstance(contenido, dict) or not isinstance(contenido.get("eventos"), list):
            raise ValueError("El Catálogo devolvió una lista de eventos inválida")
        eventos = contenido["eventos"]

        if not eventos:
            return contenido

        ids = []
        for evento in eventos:
            if not isinstance(evento, dict) or not isinstance(evento.get("id"), int):
                raise ValueError("El Catálogo devolvió un evento sin identificador válido")
            ids.append(evento["id"])

        with httpx.Client(timeout=5.0) as cliente:
            respuesta_inventario = cliente.get(
                f"{VENTAS_URL}/eventos/disponibilidad",
                params={"ids": ids},
            )
        respuesta_inventario.raise_for_status()
        inventario = respuesta_inventario.json()
        disponibilidad = inventario.get("disponibilidad")
        entradas_disponibles = inventario.get("entradas_disponibles")
        if (
            not isinstance(inventario, dict)
            or not isinstance(disponibilidad, dict)
            or not isinstance(entradas_disponibles, dict)
        ):
            raise ValueError("Ventas devolvió una disponibilidad inválida")

        for evento in eventos:
            clave = str(evento["id"])
            cantidad = entradas_disponibles.get(clave)
            disponible = disponibilidad.get(clave)
            if (
                type(cantidad) is not int
                or cantidad < 0
                or type(disponible) is not bool
                or disponible is not (cantidad > 0)
            ):
                raise ValueError("Ventas no devolvió la disponibilidad de todos los eventos")
            evento["disponible"] = disponible
            evento["entradas_disponibles"] = cantidad

        return contenido

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="Un servicio requerido tardó demasiado en responder"
        )

    except httpx.HTTPStatusError:
        raise HTTPException(
            status_code=503,
            detail="Un servicio requerido devolvió un error"
        )

    except (httpx.RequestError, ValueError, KeyError):
        raise HTTPException(
            status_code=503,
            detail="No se pudo completar la consulta del catálogo y su disponibilidad"
        )


@app.get("/eventos/{evento_id}")
def obtener_evento(evento_id: int = Path(gt=0)):
    try:
        with httpx.Client(timeout=5.0) as cliente:
            respuesta = cliente.get(f"{CATALOGO_URL}/eventos/{evento_id}")
        respuesta.raise_for_status()
        return respuesta.json()
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="El servicio de Catálogo tardó demasiado en responder")
    except httpx.HTTPStatusError as error:
        raise HTTPException(status_code=error.response.status_code, detail=error.response.json().get("detail", "Evento no encontrado"))
    except (httpx.RequestError, ValueError):
        raise HTTPException(status_code=503, detail="El servicio de Catálogo no está disponible")


@app.post("/eventos", status_code=201)
def crear_evento(
    evento: CrearEvento,
    usuario=Depends(requerir_roles("event_owner", "administrador")),
    credenciales: HTTPAuthorizationCredentials = Depends(
        autenticacion_bearer
    ),
):
    asientos = [nombre.strip() for nombre in evento.asientos or []]
    asientos_detallados = (
        jsonable_encoder(evento.asientos_detallados)
        if evento.asientos_detallados is not None
        else None
    )
    zonas = [
        {
            "nombre": zona.nombre.strip(),
            "capacidad": zona.capacidad,
            "precio_unitario": float(
                zona.precio_unitario
                if zona.precio_unitario is not None
                else evento.precio
            ),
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
        jsonable_encoder(evento, exclude={"asientos", "zonas", "asientos_detallados"}),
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

    if asientos or zonas or asientos_detallados:
        inventario = {"asientos": asientos, "zonas": zonas}
        if asientos_detallados is not None:
            inventario["asientos_detallados"] = asientos_detallados
        try:
            respuesta_ventas = _solicitar_servicio(
                "POST",
                f"{VENTAS_URL}/interno/eventos/{evento_id}/inventario",
                token,
                inventario,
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
        usuario=Depends(requerir_roles("event_owner", "administrador")),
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
        contenido = _leer_respuesta_json(respuesta, "Catálogo")
        invalidar_cache_por_cambio_evento()
        return JSONResponse(
            status_code=respuesta.status_code,
            content=contenido,
        )


@app.post(
    "/compras",
    status_code=201,
    dependencies=[Depends(requerir_roles("cliente"))],
)
def comprar_entrada(
    solicitud: SolicitudCompraAgrupada,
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

    if respuesta.status_code in (200, 201):
        usuario = verificar_token(credenciales.credentials)
        invalidar_recomendaciones_cliente(int(usuario["sub"]))

    return JSONResponse(
        status_code=respuesta.status_code,
        content=contenido,
    )


@app.get("/eventos/{evento_id}/cola")
def consultar_cola_evento(evento_id: int = Path(gt=0)):
    respuesta = _solicitar_servicio("GET", f"{VENTAS_URL}/eventos/{evento_id}/cola", "")
    _validar_respuesta_servicio(respuesta, "Ventas", (200,))
    return _leer_respuesta_json(respuesta, "Ventas")


@app.put("/administrador/eventos/{evento_id}/cola")
def configurar_cola_evento(
    configuracion: ConfiguracionColaEvento,
    evento_id: int = Path(gt=0),
    usuario=Depends(requerir_roles("administrador")),
    credenciales: HTTPAuthorizationCredentials = Depends(autenticacion_bearer),
):
    _ = usuario
    respuesta = _solicitar_servicio(
        "PUT",
        f"{VENTAS_URL}/administrador/eventos/{evento_id}/cola",
        credenciales.credentials,
        jsonable_encoder(configuracion),
    )
    _validar_respuesta_servicio(respuesta, "Ventas", (200,))
    return _leer_respuesta_json(respuesta, "Ventas")


@app.post("/eventos/{evento_id}/cola", status_code=201)
def ingresar_cola_evento(
    ingreso: IngresoColaEvento,
    evento_id: int = Path(gt=0),
    usuario=Depends(requerir_roles("cliente")),
    credenciales: HTTPAuthorizationCredentials = Depends(autenticacion_bearer),
):
    _ = usuario
    respuesta = _solicitar_servicio(
        "POST",
        f"{VENTAS_URL}/eventos/{evento_id}/cola?operation_id={quote(ingreso.operation_id, safe='')}",
        credenciales.credentials,
    )
    _validar_respuesta_servicio(respuesta, "Ventas", (200, 201))
    return JSONResponse(status_code=respuesta.status_code, content=_leer_respuesta_json(respuesta, "Ventas"))


def _consultar_solicitud_cola(solicitud_id, token):
    respuesta = _solicitar_servicio("GET", f"{VENTAS_URL}/colas/{solicitud_id}", token)
    _validar_respuesta_servicio(respuesta, "Ventas", (200,))
    return _leer_respuesta_json(respuesta, "Ventas")


@app.get("/colas/{solicitud_id}")
def consultar_solicitud_cola(
    solicitud_id: int = Path(gt=0),
    usuario=Depends(requerir_roles("cliente")),
    credenciales: HTTPAuthorizationCredentials = Depends(autenticacion_bearer),
):
    _ = usuario
    return _consultar_solicitud_cola(solicitud_id, credenciales.credentials)


@app.delete("/colas/{solicitud_id}")
def cancelar_solicitud_cola(
    solicitud_id: int = Path(gt=0),
    usuario=Depends(requerir_roles("cliente")),
    credenciales: HTTPAuthorizationCredentials = Depends(autenticacion_bearer),
):
    _ = usuario
    respuesta = _solicitar_servicio("DELETE", f"{VENTAS_URL}/colas/{solicitud_id}", credenciales.credentials)
    _validar_respuesta_servicio(respuesta, "Ventas", (200,))
    return _leer_respuesta_json(respuesta, "Ventas")


@app.get("/colas/{solicitud_id}/eventos")
def eventos_solicitud_cola(
    solicitud_id: int = Path(gt=0),
    usuario=Depends(requerir_roles("cliente")),
    credenciales: HTTPAuthorizationCredentials = Depends(autenticacion_bearer),
):
    _ = usuario

    def transmitir():
        ultimo = None
        for _ in range(60):
            try:
                contenido = _consultar_solicitud_cola(solicitud_id, credenciales.credentials)
            except HTTPException as error:
                yield f"event: error\ndata: {json.dumps(jsonable_encoder({'detail': error.detail}))}\n\n"
                return
            serializado = jsonable_encoder(contenido)
            if serializado != ultimo:
                yield f"event: estado\ndata: {json.dumps(serializado)}\n\n"
                ultimo = serializado
            if contenido.get("solicitud", {}).get("estado") in ("comprado", "cancelado", "vencido"):
                return
            time.sleep(1)

    return StreamingResponse(transmitir(), media_type="text/event-stream", headers={"Cache-Control": "no-cache"})


@app.get("/eventos/{evento_id}/inventario")
def consultar_inventario(evento_id: int = Path(gt=0)):
    try:
        with httpx.Client(timeout=5.0) as cliente:
            respuesta = cliente.get(f"{VENTAS_URL}/eventos/{evento_id}/inventario")
        respuesta.raise_for_status()
        return respuesta.json()
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="El servicio de Ventas tardó demasiado en responder")
    except httpx.HTTPStatusError as error:
        raise HTTPException(status_code=error.response.status_code, detail="Inventario no disponible")
    except (httpx.RequestError, ValueError):
        raise HTTPException(status_code=503, detail="El servicio de Ventas no está disponible")


@app.get("/saldo/mio")
def consultar_mi_saldo(
    usuario=Depends(requerir_roles("cliente")),
    credenciales: HTTPAuthorizationCredentials = Depends(autenticacion_bearer),
):
    try:
        with httpx.Client(timeout=5.0) as cliente:
            respuesta = cliente.get(
                f"{VENTAS_URL}/saldo/mio",
                headers={"Authorization": f"Bearer {credenciales.credentials}"},
            )
        respuesta.raise_for_status()
        return respuesta.json()
    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="El servicio de Ventas tardo demasiado en responder"
        )
    except httpx.HTTPStatusError as error:
        raise HTTPException(
            status_code=error.response.status_code,
            detail="No se pudo consultar el saldo"
        )
    except (httpx.RequestError, ValueError):
        raise HTTPException(
            status_code=503,
            detail="El servicio de Ventas no esta disponible"
        )

@app.get("/compras/mias")
def consultar_mis_compras(
    usuario=Depends(requerir_roles("cliente")),
    credenciales: HTTPAuthorizationCredentials = Depends(autenticacion_bearer),
):
    try:
        with httpx.Client(timeout=5.0) as cliente:
            respuesta = cliente.get(
                f"{VENTAS_URL}/compras/mias",
                headers={"Authorization": f"Bearer {credenciales.credentials}"},
            )
        respuesta.raise_for_status()
        return respuesta.json()
    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="El servicio de Ventas tardó demasiado en responder")
    except httpx.HTTPStatusError as error:
        raise HTTPException(status_code=error.response.status_code, detail="No se pudo consultar el historial")
    except (httpx.RequestError, ValueError):
        raise HTTPException(status_code=503, detail="El servicio de Ventas no está disponible")


@app.post(
    "/devoluciones",
    status_code=201,
    dependencies=[Depends(requerir_roles("cliente"))],
)
def solicitar_devolucion(
    solicitud: SolicitudDevolucion,
    credenciales: HTTPAuthorizationCredentials = Depends(autenticacion_bearer),
):
    respuesta = _solicitar_servicio(
        "POST",
        f"{VENTAS_URL.rstrip('/')}/devoluciones",
        credenciales.credentials,
        solicitud.model_dump(),
    )
    _validar_respuesta_servicio(respuesta, "Ventas", (200, 201))
    return JSONResponse(
        status_code=respuesta.status_code,
        content=_leer_respuesta_json(respuesta, "Ventas"),
    )


@app.get("/devoluciones/mias")
def consultar_mis_devoluciones(
    usuario=Depends(requerir_roles("cliente")),
    credenciales: HTTPAuthorizationCredentials = Depends(autenticacion_bearer),
):
    _ = usuario
    respuesta = _solicitar_servicio(
        "GET",
        f"{VENTAS_URL.rstrip('/')}/devoluciones/mias",
        credenciales.credentials,
    )
    _validar_respuesta_servicio(respuesta, "Ventas", (200,))
    return _leer_respuesta_json(respuesta, "Ventas")


@app.get("/administrador/devoluciones")
def consultar_devoluciones_administrativas(
    usuario=Depends(requerir_roles("administrador")),
    credenciales: HTTPAuthorizationCredentials = Depends(autenticacion_bearer),
):
    _ = usuario
    respuesta = _solicitar_servicio(
        "GET",
        f"{VENTAS_URL.rstrip('/')}/administrador/devoluciones",
        credenciales.credentials,
    )
    _validar_respuesta_servicio(respuesta, "Ventas", (200,))
    return _leer_respuesta_json(respuesta, "Ventas")


@app.patch("/administrador/devoluciones/{devolucion_id}")
def decidir_devolucion_administrativa(
    solicitud: DecisionDevolucion,
    devolucion_id: int = Path(gt=0),
    usuario=Depends(requerir_roles("administrador")),
    credenciales: HTTPAuthorizationCredentials = Depends(autenticacion_bearer),
):
    _ = usuario
    respuesta = _solicitar_servicio(
        "PATCH",
        f"{VENTAS_URL.rstrip('/')}/administrador/devoluciones/{devolucion_id}",
        credenciales.credentials,
        solicitud.model_dump(),
    )
    _validar_respuesta_servicio(respuesta, "Ventas", (200,))
    contenido = _leer_respuesta_json(respuesta, "Ventas")
    devolucion = contenido.get("devolucion")
    if (
        solicitud.decision == "aprobada"
        and isinstance(devolucion, dict)
        and type(devolucion.get("cliente_id")) is int
    ):
        invalidar_recomendaciones_cliente(devolucion["cliente_id"])
    return contenido


@app.get("/recomendaciones/mias")
def consultar_mis_recomendaciones(
    limite: int = Query(default=10, ge=1, le=50),
    usuario=Depends(requerir_roles("cliente")),
    credenciales: HTTPAuthorizationCredentials = Depends(autenticacion_bearer),
):
    recomendaciones = recomponer_recomendaciones_cacheadas(
        CATALOGO_URL,
        VENTAS_URL,
        credenciales.credentials,
        int(usuario["sub"]),
        limite,
    )
    return {
        "limite": limite,
        "recomendaciones": [
            {
                "evento": recomendacion.evento,
                "motivo": recomendacion.motivo,
            }
            for recomendacion in recomendaciones
        ],
        "cache": {
            "catalogo_ttl_segundos": int(CATALOGO_TTL_SECONDS),
            "recomendaciones_ttl_segundos": int(RECOMENDACIONES_TTL_SECONDS),
        },
    }
@app.get("/organizador/eventos")
def listar_eventos_del_organizador(
    usuario=Depends(requerir_roles("event_owner", "administrador")),
    credenciales=Depends(autenticacion_bearer),
):
    respuesta = _solicitar_servicio(
        "GET",
        f"{CATALOGO_URL}/organizador/eventos",
        credenciales.credentials,
    )

    return JSONResponse(
        status_code=respuesta.status_code,
        content=respuesta.json(),
    )

@app.post("/imagenes", status_code=201, dependencies=[Depends(requerir_roles("event_owner", "administrador"))])
def cargar_imagen(archivo: UploadFile = File(...), credenciales: HTTPAuthorizationCredentials = Depends(autenticacion_bearer)):
    datos = archivo.file.read(5 * 1024 * 1024 + 1)
    if len(datos) > 5 * 1024 * 1024:
        raise HTTPException(413, "La imagen supera los 5 MB")
    try:
        with httpx.Client(timeout=15.0) as cliente:
            respuesta = cliente.post(f"{CATALOGO_URL}/interno/imagenes", headers={"Authorization": f"Bearer {credenciales.credentials}"}, files={"archivo": ("imagen", datos, archivo.content_type or "application/octet-stream")})
    except httpx.TimeoutException as error:
        raise HTTPException(504, "Catálogo tardó demasiado en responder") from error
    except httpx.RequestError as error:
        raise HTTPException(503, "Catálogo no está disponible") from error
    _validar_respuesta_servicio(respuesta, "Catálogo", (201,))
    contenido = _leer_respuesta_json(respuesta, "Catálogo")
    ruta = contenido.get("ruta")
    if not isinstance(ruta, str) or not re.fullmatch(r"/imagenes/[a-f0-9]{32}\.(jpg|png|webp)", ruta):
        raise HTTPException(502, "Catálogo devolvió una ruta inválida")
    return {"ruta": ruta}

@app.get("/imagenes/{nombre}")
def obtener_imagen(nombre: str):
    if not re.fullmatch(r"[a-f0-9]{32}\.(jpg|png|webp)", nombre):
        raise HTTPException(404, "Imagen no encontrada")
    try:
        with httpx.Client(timeout=10.0) as cliente:
            respuesta = cliente.get(f"{CATALOGO_URL}/imagenes/{nombre}")
    except httpx.TimeoutException as error:
        raise HTTPException(504, "Catálogo tardó demasiado en responder") from error
    except httpx.RequestError as error:
        raise HTTPException(503, "Catálogo no está disponible") from error
    _validar_respuesta_servicio(respuesta, "Catálogo", (200,))
    tipo = {"jpg": "image/jpeg", "png": "image/png", "webp": "image/webp"}[nombre.rsplit(".", 1)[1]]
    return Response(content=respuesta.content, media_type=tipo, headers={"X-Content-Type-Options": "nosniff"})


@app.patch("/eventos/{evento_id}", dependencies=[Depends(requerir_roles("event_owner", "administrador"))])
def editar_evento(evento: ActualizarEvento, evento_id: int = Path(gt=0), credenciales: HTTPAuthorizationCredentials = Depends(autenticacion_bearer)):
    respuesta = _solicitar_servicio("PATCH", f"{CATALOGO_URL}/eventos/{evento_id}", credenciales.credentials, jsonable_encoder(evento, exclude_unset=True))
    _validar_respuesta_servicio(respuesta, "Catálogo", (200,))
    contenido = _leer_respuesta_json(respuesta, "Catálogo")
    invalidar_cache_por_cambio_evento()
    return contenido


@app.delete("/eventos/{evento_id}")
def eliminar_evento(evento_id: int = Path(gt=0), usuario=Depends(requerir_roles("event_owner", "administrador")), credenciales=Depends(autenticacion_bearer)):
    try:
        with httpx.Client(timeout=20) as cliente:
            r = cliente.delete(f"{CATALOGO_URL}/eventos/{evento_id}", headers={"Authorization": f"Bearer {credenciales.credentials}"})
    except httpx.RequestError as error: raise HTTPException(503, "No se confirmó la eliminación. Reintentá.") from error
    _validar_respuesta_servicio(r, "Catálogo", (200,))
    contenido = _leer_respuesta_json(r, "Catálogo")
    invalidar_cache_por_cambio_evento()
    return contenido


@app.post("/eventos/{evento_id}/cancelacion")
def cancelar_evento(
    evento_id: int = Path(gt=0),
    usuario=Depends(requerir_roles("administrador")),
    credenciales=Depends(autenticacion_bearer),
):
    invalidar_cache_por_cambio_evento()

    try:
        with httpx.Client(timeout=40) as cliente:
            r = cliente.post(
                f"{CATALOGO_URL}/eventos/{evento_id}/cancelacion",
                headers={
                    "Authorization": f"Bearer {credenciales.credentials}"
                },
            )

        _validar_respuesta_servicio(r, "Catalogo", (200,))
        return _leer_respuesta_json(r, "Catalogo")

    except httpx.RequestError as error:
        raise HTTPException(
            503,
            "No se confirmo la cancelacion. Reintenta."
        ) from error

    finally:
        invalidar_cache_por_cambio_evento()
