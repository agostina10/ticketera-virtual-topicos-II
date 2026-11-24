from fastapi import Depends, FastAPI, HTTPException, Path

from app.autenticacion import requerir_roles

from .database import (
    consultar_eventos_publicados,
    consultar_publicacion_evento,
)


app = FastAPI(
    title="Ticketera Virtual - Servicio de Catálogo",
    version="1.0.0"
)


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