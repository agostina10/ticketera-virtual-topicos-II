
from fastapi import Depends, FastAPI, HTTPException, Path, Response
from fastapi.security import HTTPAuthorizationCredentials

from app.autenticacion import (
    requerir_roles,
    esquema_seguridad,
)
from app.eventos import CrearEvento
from app.http_logging import install_http_request_logging

from .database import (
    consultar_eventos_publicados,
    consultar_publicacion_evento,
    eliminar_evento_borrador,
    es_borrador_del_organizador,
    guardar_evento,
    publicar_evento as marcar_evento_publicado,
)
from .ventas_client import (
    InventarioNoDisponibleError,
    VentasTimeoutError,
    VentasUnavailableError,
    confirmar_inventario_disponible,
)


app = FastAPI(
    title="Ticketera Virtual - Servicio de Catálogo",
    version="1.0.0"
)
install_http_request_logging(app, "catalogo")


@app.get("/health")
def verificar_estado():
    return {
        "servicio": "catalogo",
        "estado": "activo"
    }


@app.get("/eventos")
def listar_eventos():
    eventos = consultar_eventos_publicados()

    return {
        "total": len(eventos),
        "eventos": eventos
    }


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
    usuario=Depends(requerir_roles("event_owner")),
):
    evento_id = guardar_evento(
        evento.nombre,
        evento.descripcion,
        evento.fecha.isoformat(),
        evento.lugar,
        int(usuario["sub"]),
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
    usuario=Depends(requerir_roles("event_owner")),
    credenciales: HTTPAuthorizationCredentials = Depends(esquema_seguridad),
):
    organizador_id = int(usuario["sub"])
    if not es_borrador_del_organizador(evento_id, organizador_id):
        raise HTTPException(
            status_code=404,
            detail=(
                "Evento no encontrado, no pertenece al organizador "
                "o ya está publicado"
            ),
        )

    try:
        confirmar_inventario_disponible(
            evento_id,
            credenciales.credentials,
        )
    except InventarioNoDisponibleError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except VentasTimeoutError as error:
        raise HTTPException(status_code=504, detail=str(error)) from error
    except VentasUnavailableError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error

    if not marcar_evento_publicado(evento_id, organizador_id):
        raise HTTPException(
            status_code=404,
            detail=(
                "Evento no encontrado, no pertenece al organizador "
                "o ya está publicado"
            ),
        )

    return {
        "mensaje": "Evento publicado correctamente",
        "id": evento_id,
        "estado": "publicado",
    }


@app.delete(
    "/interno/eventos/{evento_id}/borrador",
    status_code=204,
    include_in_schema=False,
)
def compensar_borrador(
    evento_id: int = Path(gt=0),
    usuario=Depends(requerir_roles("event_owner")),
):
    eliminado = eliminar_evento_borrador(
        evento_id,
        int(usuario["sub"]),
    )
    if not eliminado:
        raise HTTPException(
            status_code=404,
            detail="No se encontró un borrador propio para compensar",
        )

    return Response(status_code=204)
