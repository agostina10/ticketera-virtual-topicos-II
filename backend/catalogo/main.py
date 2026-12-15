import os
import re
import logging
from io import BytesIO
from pathlib import Path as FilePath
from uuid import uuid4
from PIL import Image, UnidentifiedImageError
from fastapi import File, UploadFile
from fastapi.responses import FileResponse

from fastapi import Depends, FastAPI, HTTPException, Path, Response, Query
from fastapi.security import HTTPAuthorizationCredentials

from app.autenticacion import (
    requerir_roles,
    esquema_seguridad,
)
from app.eventos import ActualizarEvento, CrearEvento
from app.http_logging import install_http_request_logging

from .database import (
    preparar_cancelacion,
    finalizar_cancelacion,
    consultar_evento_publicado,
    consultar_eventos_publicados,
    consultar_publicacion_evento,
    consultar_propiedad_y_estado_evento,
    consultar_todos_los_eventos,
    consultar_eventos_del_organizador,
    contar_eventos_del_organizador,
    actualizar_evento_administrativo,
    eliminar_evento_borrador,
    guardar_evento,
    publicar_evento as marcar_evento_publicado,
)
from .ventas_client import (
    InventarioNoDisponibleError,
    VentasTimeoutError,
    VentasUnavailableError,
    confirmar_inventario_disponible,
)

logger = logging.getLogger("uvicorn.error").getChild("catalogo")


app = FastAPI(
    title="Ticketera Virtual - Servicio de Catálogo",
    version="1.0.0"
)
install_http_request_logging(app, "catalogo")

CATEGORIAS_MUSICA = {"música", "música en vivo"}


def _normalizar_categoria(valor):
    return " ".join(valor.casefold().split())


@app.get("/health")
def verificar_estado():
    return {
        "servicio": "catalogo",
        "estado": "activo"
    }


@app.get("/eventos")
def listar_eventos(
    nombre: str | None = Query(default=None),
    ciudad: str | None = Query(default=None),
    categoria: str | None = Query(default=None),
    fecha: str | None = Query(default=None),
):
    eventos = consultar_eventos_publicados()
    nombre = nombre.strip().lower() if nombre else None
    ciudad = ciudad.strip().lower() if ciudad else None
    categoria = _normalizar_categoria(categoria) if categoria else None
    fecha = fecha.strip() if fecha else None

    if nombre:
        eventos = [e for e in eventos if nombre in e["nombre"].lower()]
    if ciudad:
        eventos = [e for e in eventos if ciudad in e["ciudad"].lower()]
    if categoria:
        if categoria in CATEGORIAS_MUSICA:
            eventos = [
                e for e in eventos
                if _normalizar_categoria(e["categoria"]) in CATEGORIAS_MUSICA
            ]
        else:
            eventos = [
                e for e in eventos
                if categoria in _normalizar_categoria(e["categoria"])
            ]
    if fecha:
        eventos = [e for e in eventos if str(e["fecha"]).startswith(fecha)]

    return {"total": len(eventos), "eventos": eventos}


@app.get("/eventos/{evento_id}")
def obtener_evento(evento_id: int = Path(gt=0)):
    evento = consultar_evento_publicado(evento_id)
    if evento is None:
        raise HTTPException(status_code=404, detail="Evento no encontrado")
    return evento


@app.get(
    "/administrador/eventos",
    dependencies=[Depends(requerir_roles("administrador"))],
    include_in_schema=False,
)
def listar_eventos_administrativos():
    eventos = consultar_todos_los_eventos()
    return {"total": len(eventos), "eventos": eventos}


@app.patch(
    "/administrador/eventos/{evento_id}",
    dependencies=[Depends(requerir_roles("administrador"))],
    include_in_schema=False,
)
def actualizar_evento_administrativo_endpoint(
    actualizacion: ActualizarEvento,
    evento_id: int = Path(gt=0),
):
    cambios = actualizacion.model_dump(exclude_unset=True)
    if "fecha" in cambios:
        cambios["fecha"] = cambios["fecha"].isoformat()

    try:
        evento = actualizar_evento_administrativo(evento_id, cambios)
    except ValueError as error:
        raise HTTPException(409, str(error)) from error
    if evento is None:
        raise HTTPException(status_code=404, detail="Evento no encontrado")
    return evento


@app.get(
    "/interno/eventos/{evento_id}/publicacion",
    dependencies=[Depends(requerir_roles("cliente"))],
    include_in_schema=False,
)
def consultar_publicacion(
    evento_id: int = Path(gt=0)
):
    publicacion = consultar_publicacion_evento(evento_id)

    if publicacion is None:
        raise HTTPException(
            status_code=404,
            detail="Evento no encontrado"
        )

    return publicacion


@app.post("/eventos", status_code=201, include_in_schema=False)
def crear_evento(
    evento: CrearEvento,
    usuario=Depends(requerir_roles("event_owner", "administrador")),
):
    evento_id = guardar_evento(
        evento.nombre,
        evento.descripcion,
        evento.fecha.isoformat(),
        evento.lugar,
        int(usuario["sub"]),
        evento.ciudad,
        evento.categoria,
        evento.precio,
        evento.imagen,
        evento.capacidad,
        evento.modalidad,
    )

    logger.info(
        "Evento creado: evento_id=%s usuario_id=%s estado=borrador",
        evento_id,
        usuario["sub"],
    )

    return {
        "mensaje": "Evento creado correctamente",
        "id": evento_id,
        "nombre": evento.nombre,
        "estado": "borrador",
    }

@app.patch("/eventos/{evento_id}/publicar", include_in_schema=False)
def publicar_evento_endpoint(
    evento_id: int = Path(gt=0),
    usuario=Depends(requerir_roles("event_owner", "administrador")),
    credenciales: HTTPAuthorizationCredentials = Depends(esquema_seguridad),
):
    logger.info(
        "Solicitud de publicación: evento_id=%s usuario_id=%s",
        evento_id,
        usuario["sub"],
    )

    es_administrador = usuario["rol"] == "administrador"
    propietario_y_estado = consultar_propiedad_y_estado_evento(evento_id)

    if propietario_y_estado is None or propietario_y_estado["estado"] != "borrador":
        logger.warning(
            "Publicación rechazada: evento inexistente o no es borrador evento_id=%s",
            evento_id,
        )
        raise HTTPException(
            status_code=404,
            detail=(
                "Evento no encontrado, no pertenece al organizador "
                "o ya está publicado"
            ),
        )

    if (
        not es_administrador
        and propietario_y_estado["organizador_id"] != int(usuario["sub"])
    ):
        logger.warning(
            "Publicación no autorizada: evento_id=%s usuario_id=%s",
            evento_id,
            usuario["sub"],
        )
        raise HTTPException(
            status_code=403,
            detail="El evento pertenece a otro organizador",
        )

    organizador_id = None if es_administrador else int(usuario["sub"])

    try:
        confirmar_inventario_disponible(
            evento_id,
            credenciales.credentials,
        )
    except InventarioNoDisponibleError as error:
        logger.warning(
            "Publicación rechazada: inventario no disponible evento_id=%s",
            evento_id,
        )
        raise HTTPException(status_code=409, detail=str(error)) from error

    except VentasTimeoutError as error:
        logger.warning(
            "Timeout de Ventas: evento_id=%s",
            evento_id,
        )
        raise HTTPException(status_code=504, detail=str(error)) from error

    except VentasUnavailableError as error:
        logger.error(
            "Servicio de Ventas no disponible: evento_id=%s",
            evento_id,
        )
        raise HTTPException(status_code=503, detail=str(error)) from error

    if not marcar_evento_publicado(evento_id, organizador_id):
        logger.warning(
            "No se pudo publicar el evento: evento_id=%s",
            evento_id,
        )
        raise HTTPException(
            status_code=404,
            detail=(
                "Evento no encontrado, no pertenece al organizador "
                "o ya está publicado"
            ),
        )

    logger.info(
        "Evento publicado correctamente: evento_id=%s usuario_id=%s",
        evento_id,
        usuario["sub"],
    )

    return {
        "mensaje": "Evento publicado correctamente",
        "id": evento_id,
        "estado": "publicado",
    }


@app.get(
    "/interno/eventos/{evento_id}/gestion",
    status_code=204,
    include_in_schema=False,
)
def autorizar_gestion_evento(
    evento_id: int = Path(gt=0),
    usuario=Depends(requerir_roles("event_owner", "administrador")),
):
    propietario_y_estado = consultar_propiedad_y_estado_evento(evento_id)
    if propietario_y_estado is None or propietario_y_estado["estado"] != "borrador":
        raise HTTPException(
            status_code=404,
            detail="Solo se puede gestionar el borrador de un evento",
        )
    if (
        usuario["rol"] != "administrador"
        and propietario_y_estado["organizador_id"] != int(usuario["sub"])
    ):
        raise HTTPException(
            status_code=403,
            detail="El evento pertenece a otro organizador",
        )


@app.delete(
    "/interno/eventos/{evento_id}/borrador",
    status_code=204,
    include_in_schema=False,
)
def compensar_borrador(
    evento_id: int = Path(gt=0),
    usuario=Depends(requerir_roles("event_owner", "administrador")),
):
    eliminado = eliminar_evento_borrador(
        evento_id,
        None if usuario["rol"] == "administrador" else int(usuario["sub"]),
    )
    if not eliminado:
        raise HTTPException(
            status_code=404,
            detail="No se encontró un borrador propio para compensar",
        )

    return Response(status_code=204)


@app.get("/organizador/eventos")
def listar_eventos_del_organizador(
    usuario=Depends(requerir_roles("event_owner", "administrador")),
):
    organizador_id = int(usuario["sub"])
    eventos = consultar_eventos_del_organizador(organizador_id)

    return {
        "total": len(eventos),
        "eventos": eventos,
    }


@app.get(
    "/interno/usuarios/{usuario_id}/referencias",
    include_in_schema=False,
)
def consultar_referencias_usuario(
    usuario_id: int = Path(gt=0),
    usuario=Depends(requerir_roles("administrador")),
):
    return {
        "usuario_id": usuario_id,
        "referencias": contar_eventos_del_organizador(usuario_id),
    }


MAX_IMAGEN = 5 * 1024 * 1024
CARPETA_IMAGENES = FilePath(os.getenv("TICKETERA_IMAGENES_DIR", str(FilePath.home() / ".ticketera" / "catalogo" / "imagenes")))
FORMATOS_IMAGEN = {"JPEG": ("jpg", "image/jpeg"), "PNG": ("png", "image/png"), "WEBP": ("webp", "image/webp")}

@app.post("/interno/imagenes", status_code=201, include_in_schema=False)
def cargar_imagen(archivo: UploadFile = File(...), usuario=Depends(requerir_roles("event_owner", "administrador"))):
    datos = archivo.file.read(MAX_IMAGEN + 1)
    if len(datos) > MAX_IMAGEN:
        raise HTTPException(413, "La imagen supera los 5 MB")
    try:
        with Image.open(BytesIO(datos)) as imagen:
            formato = imagen.format
            if formato not in FORMATOS_IMAGEN or imagen.width * imagen.height > 25000000:
                raise ValueError("Formato o dimensiones inválidos")
            imagen.verify()
        with Image.open(BytesIO(datos)) as imagen:
            imagen.load()
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError, SyntaxError) as error:
        raise HTTPException(422, "Seleccioná una imagen JPG, PNG o WEBP válida") from error
    extension, _ = FORMATOS_IMAGEN[formato]
    nombre = f"{uuid4().hex}.{extension}"
    CARPETA_IMAGENES.mkdir(parents=True, exist_ok=True)
    (CARPETA_IMAGENES / nombre).write_bytes(datos)
    return {"ruta": f"/imagenes/{nombre}"}

@app.get("/imagenes/{nombre}", include_in_schema=False)
def obtener_imagen(nombre: str):
    if not re.fullmatch(r"[a-f0-9]{32}\.(jpg|png|webp)", nombre):
        raise HTTPException(404, "Imagen no encontrada")
    ruta = CARPETA_IMAGENES / nombre
    if not ruta.is_file():
        raise HTTPException(404, "Imagen no encontrada")
    tipo = {"jpg": "image/jpeg", "png": "image/png", "webp": "image/webp"}[ruta.suffix[1:]]
    return FileResponse(ruta, media_type=tipo, headers={"X-Content-Type-Options": "nosniff"})


@app.patch("/eventos/{evento_id}", include_in_schema=False)
def editar_evento(
    evento: ActualizarEvento,
    evento_id: int = Path(gt=0),
    usuario=Depends(requerir_roles("event_owner", "administrador")),
):
    logger.info(
        "Solicitud de edición: evento_id=%s usuario_id=%s",
        evento_id,
        usuario["sub"],
    )

    actual = consultar_propiedad_y_estado_evento(evento_id)

    if actual is not None and actual["estado"] != "borrador":
        logger.warning(
            "Edición rechazada: evento no es borrador evento_id=%s",
            evento_id,
        )
        raise HTTPException(409, "Solo se editan borradores")

    cambios = evento.model_dump(exclude_unset=True)

    if "fecha" in cambios:
        cambios["fecha"] = cambios["fecha"].isoformat()

    propietario = None if usuario["rol"] == "administrador" else int(usuario["sub"])

    try:
        resultado = actualizar_evento_administrativo(
            evento_id,
            cambios,
            organizador_id=propietario,
        )
    except ValueError as error:
        raise HTTPException(409, str(error)) from error
    except PermissionError as error:
        logger.warning(
            "Edición no autorizada: evento_id=%s motivo=%s",
            evento_id,
            str(error),
        )
        raise HTTPException(403, str(error)) from error

    if resultado is None:
        logger.warning(
            "Edición rechazada: evento inexistente evento_id=%s",
            evento_id,
        )
        raise HTTPException(404, "Evento no encontrado")

    logger.info(
        "Evento editado correctamente: evento_id=%s usuario_id=%s",
        evento_id,
        usuario["sub"],
    )

    return resultado


from .database import preparar_eliminacion, finalizar_eliminacion
import httpx

@app.get("/interno/eventos/{evento_id}/eliminacion", include_in_schema=False)
def autorizar_eliminacion(evento_id: int = Path(gt=0), usuario=Depends(requerir_roles("event_owner", "administrador"))):
    e = consultar_propiedad_y_estado_evento(evento_id)
    if e is None or e["estado"] not in ("eliminando_borrador", "eliminando_publicado"):
        raise HTTPException(409, "El evento no está en proceso de eliminación")
    if usuario["rol"] != "administrador" and e["organizador_id"] != int(usuario["sub"]):
        raise HTTPException(403, "El evento pertenece a otro organizador")
    return {"autorizado": True}

@app.delete("/eventos/{evento_id}", include_in_schema=False)
def eliminar_evento(
    evento_id: int = Path(gt=0),
    usuario=Depends(requerir_roles("administrador", "event_owner")),
    credenciales=Depends(esquema_seguridad),
):
    usuario_id = int(usuario["sub"])

    logger.info(
        "Solicitud de eliminación: evento_id=%s usuario_id=%s",
        evento_id,
        usuario_id,
    )

    try:
        estado = preparar_eliminacion(evento_id, None if usuario["rol"] == "administrador" else usuario_id)

    except PermissionError as error:
        logger.warning(
            "Eliminación no autorizada: evento_id=%s motivo=%s",
            evento_id,
            str(error),
        )
        raise HTTPException(403, str(error)) from error

    except ValueError as error:
        logger.warning(
            "Eliminación rechazada: evento_id=%s motivo=%s",
            evento_id,
            str(error),
        )
        raise HTTPException(409, str(error)) from error

    if estado is None:
        logger.warning(
            "Eliminación rechazada: evento inexistente evento_id=%s",
            evento_id,
        )
        raise HTTPException(404, "Evento no encontrado")

    url = os.getenv("VENTAS_URL", "http://127.0.0.1:8003").rstrip("/")

    try:
        r = httpx.delete(
            f"{url}/interno/eventos/{evento_id}/inventario",
            headers={
                "Authorization": f"Bearer {credenciales.credentials}"
            },
            timeout=10,
        )

    except httpx.RequestError as error:
        logger.error(
            "Error de comunicación con Ventas al eliminar evento_id=%s",
            evento_id,
        )
        raise HTTPException(
            503,
            "Eliminación pendiente. Reintentá desde el panel.",
        ) from error

    if r.status_code == 409:
        finalizar_eliminacion(evento_id, estado, restaurar=True)
        logger.warning(
            "Eliminación rechazada: existen compras asociadas evento_id=%s",
            evento_id,
        )
        raise HTTPException(
            409,
            "No se puede eliminar un evento con compras asociadas",
        )

    if r.status_code != 204:
        logger.error(
            "Eliminación pendiente: Ventas respondió status=%s evento_id=%s",
            r.status_code,
            evento_id,
        )
        raise HTTPException(
            503,
            "Eliminación pendiente. Reintentá desde el panel.",
        )

    finalizar_eliminacion(evento_id, estado)

    logger.info(
        "Evento eliminado correctamente: evento_id=%s usuario_id=%s",
        evento_id,
        usuario_id,
    )

    return {"mensaje": "Evento eliminado correctamente"}


@app.post("/eventos/{evento_id}/cancelacion", include_in_schema=False)
def cancelar_evento(
    evento_id: int = Path(gt=0),
    usuario=Depends(requerir_roles("administrador")),
    credenciales=Depends(esquema_seguridad),
):
    try:
        estado = preparar_cancelacion(evento_id)
    except ValueError as error:
        raise HTTPException(409, str(error)) from error

    if estado is None:
        raise HTTPException(404, "Evento no encontrado")

    if estado == "cancelado":
        return {"evento_id": evento_id, "estado": "cancelado"}

    url = os.getenv("VENTAS_URL", "http://127.0.0.1:8003").rstrip("/")

    try:
        r = httpx.post(
            f"{url}/interno/eventos/{evento_id}/cancelacion",
            headers={
                "Authorization": f"Bearer {credenciales.credentials}"
            },
            timeout=30,
        )
    except httpx.RequestError as error:
        logger.error(
            "Cancelacion pendiente: evento_id=%s",
            evento_id,
        )
        raise HTTPException(
            503, "Cancelacion pendiente. Reintente la operacion."
        ) from error

    if r.status_code != 200:
        raise HTTPException(
            409 if r.status_code == 409 else 503,
            "No se confirmaron los reintegros. Cancelacion pendiente."
        )

    finalizar_cancelacion(evento_id)

    logger.info(
        "Evento cancelado: evento_id=%s administrador_id=%s",
        evento_id,
        usuario["sub"],
    )

    return {"evento_id": evento_id, "estado": "cancelado"}


@app.get(
    "/interno/eventos/{evento_id}/cancelacion",
    status_code=204,
    include_in_schema=False,
)
def autorizar_cancelacion_evento(
    evento_id: int = Path(gt=0),
    usuario=Depends(requerir_roles("administrador")),
):
    evento = consultar_propiedad_y_estado_evento(evento_id)

    if evento is None:
        raise HTTPException(
            status_code=404,
            detail="Evento no encontrado",
        )

    if evento["estado"] not in ("cancelando", "cancelado"):
        raise HTTPException(
            status_code=409,
            detail="El evento no esta en proceso de cancelacion",
        )

    return Response(status_code=204)
