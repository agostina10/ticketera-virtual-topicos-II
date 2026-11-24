import os

from sqlalchemy import create_engine, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from .models import Evento


def obtener_catalogo_database_url():
    url = os.environ.get("CATALOGO_DATABASE_URL")

    if not url:
        raise RuntimeError(
            "Falta configurar CATALOGO_DATABASE_URL."
        )

    if make_url(url).get_backend_name() != "postgresql":
        raise RuntimeError(
            "CATALOGO_DATABASE_URL debe apuntar a PostgreSQL."
        )

    return url


CATALOGO_DATABASE_URL = obtener_catalogo_database_url()

engine = create_engine(
    CATALOGO_DATABASE_URL,
    pool_pre_ping=True
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False
)


def conectar():
    return engine.connect()


def consultar_eventos_publicados():
    with SessionLocal() as session:
        eventos = session.execute(
            select(Evento)
            .where(Evento.estado == "publicado")
            .order_by(Evento.fecha.asc())
        ).scalars().all()

        return [
            {
                "id": evento.id,
                "nombre": evento.nombre,
                "descripcion": evento.descripcion,
                "fecha": evento.fecha,
                "lugar": evento.lugar,
            }
            for evento in eventos
        ]


def consultar_publicacion_evento(evento_id):
    with SessionLocal() as session:
        evento = session.execute(
            select(Evento.id, Evento.estado)
            .where(Evento.id == evento_id)
        ).first()

        if evento is None:
            return None

        return {
            "evento_id": evento.id,
            "publicado": evento.estado == "publicado",
        }
