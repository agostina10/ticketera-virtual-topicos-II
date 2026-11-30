import os

from sqlalchemy import create_engine, delete, select, update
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


def es_borrador_del_organizador(evento_id, organizador_id):
    with SessionLocal() as session:
        return session.execute(
            select(Evento.id).where(
                Evento.id == evento_id,
                Evento.organizador_id == organizador_id,
                Evento.estado == "borrador",
            )
        ).first() is not None


def guardar_evento(nombre, descripcion, fecha, lugar, organizador_id):
    with SessionLocal.begin() as session:
        evento = Evento(
            nombre=nombre,
            descripcion=descripcion,
            fecha=fecha,
            lugar=lugar,
            organizador_id=organizador_id,
            estado="borrador"
        )

        session.add(evento)
        session.flush()

        return evento.id


def publicar_evento(evento_id, organizador_id):
    with SessionLocal.begin() as session:
        resultado = session.execute(
            update(Evento)
            .where(
                Evento.id == evento_id,
                Evento.organizador_id == organizador_id,
                Evento.estado == "borrador",
            )
            .values(estado="publicado")
        )

        return resultado.rowcount == 1


def eliminar_evento_borrador(evento_id, organizador_id):
    with SessionLocal.begin() as session:
        resultado = session.execute(
            delete(Evento).where(
                Evento.id == evento_id,
                Evento.organizador_id == organizador_id,
                Evento.estado == "borrador",
            )
        )

        return resultado.rowcount == 1