
from fastapi import Depends, FastAPI, HTTPException, Path, Response, Query
from fastapi.security import HTTPAuthorizationCredentials

from app.autenticacion import (
    requerir_roles,
    esquema_seguridad,
)
from app.eventos import ActualizarEvento, CrearEvento
from app.http_logging import install_http_request_logging

from .database import (
    consultar_evento_publicado,
    consultar_eventos_publicados,
    consultar_publicacion_evento,
    consultar_propiedad_y_estado_evento,
    consultar_todos_los_eventos,
    consultar_eventos_del_organizador,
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

    evento = actualizar_evento_administrativo(evento_id, cambios)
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
    es_administrador = usuario["rol"] == "administrador"
    propietario_y_estado = consultar_propiedad_y_estado_evento(evento_id)
    if propietario_y_estado is None or propietario_y_estado["estado"] != "borrador":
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
