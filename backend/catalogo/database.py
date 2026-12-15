import os

from sqlalchemy import create_engine, delete, func, select, update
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
                "ciudad": evento.ciudad,
                "categoria": evento.categoria,
                "precio": float(evento.precio),
                "imagen": evento.imagen,
                "capacidad": evento.capacidad,
                "modalidad": evento.modalidad,
            }
            for evento in eventos
        ]


def consultar_todos_los_eventos():
    with SessionLocal() as session:
        eventos = session.execute(
            select(Evento).order_by(Evento.fecha.asc(), Evento.id.asc())
        ).scalars().all()

        return [
            {
                "id": evento.id,
                "nombre": evento.nombre,
                "descripcion": evento.descripcion,
                "fecha": evento.fecha,
                "lugar": evento.lugar,
                "ciudad": evento.ciudad,
                "categoria": evento.categoria,
                "precio": float(evento.precio),
                "imagen": evento.imagen,
                "capacidad": evento.capacidad,
                "modalidad": evento.modalidad,
                "organizador_id": evento.organizador_id,
                "estado": evento.estado,
            }
            for evento in eventos
        ]


def actualizar_evento_administrativo(evento_id, cambios, organizador_id=None):
    with SessionLocal.begin() as session:
        evento = session.execute(select(Evento).where(Evento.id == evento_id).with_for_update()).scalar_one_or_none()
        if evento is None:
            return None
        if organizador_id is not None and evento.organizador_id != organizador_id:
            raise PermissionError("El evento pertenece a otro organizador")

        if evento.estado not in ("borrador", "publicado"):
            raise ValueError("El estado del evento no permite su edicion")

        if organizador_id is not None and evento.estado != "borrador":
            raise ValueError("Solo se editan borradores")

        for campo, valor in cambios.items():
            setattr(evento, campo, valor)

        return {
            "id": evento.id,
            "nombre": evento.nombre,
            "descripcion": evento.descripcion,
            "fecha": evento.fecha,
            "lugar": evento.lugar,
            "ciudad": evento.ciudad,
            "categoria": evento.categoria,
            "precio": float(evento.precio),
            "imagen": evento.imagen,
            "capacidad": evento.capacidad,
            "modalidad": evento.modalidad,
            "organizador_id": evento.organizador_id,
            "estado": evento.estado,
        }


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


def consultar_propiedad_y_estado_evento(evento_id):
    with SessionLocal() as session:
        evento = session.execute(
            select(Evento.organizador_id, Evento.estado)
            .where(Evento.id == evento_id)
        ).first()

        if evento is None:
            return None

        return {
            "organizador_id": evento.organizador_id,
            "estado": evento.estado,
        }


def consultar_evento_publicado(evento_id):
    with SessionLocal() as session:
        evento = session.execute(
            select(Evento).where(
                Evento.id == evento_id,
                Evento.estado == "publicado",
            )
        ).scalars().first()

        if evento is None:
            return None

        return {
            "id": evento.id,
            "nombre": evento.nombre,
            "descripcion": evento.descripcion,
            "fecha": evento.fecha,
            "lugar": evento.lugar,
            "ciudad": evento.ciudad,
            "categoria": evento.categoria,
            "precio": float(evento.precio),
            "imagen": evento.imagen,
            "capacidad": evento.capacidad,
            "modalidad": evento.modalidad,
        }


def es_borrador_del_organizador(evento_id, organizador_id):
    condiciones = [
        Evento.id == evento_id,
        Evento.estado == "borrador",
    ]
    if organizador_id is not None:
        condiciones.append(Evento.organizador_id == organizador_id)

    with SessionLocal() as session:
        return session.execute(
            select(Evento.id).where(*condiciones)
        ).first() is not None


def guardar_evento(
    nombre,
    descripcion,
    fecha,
    lugar,
    organizador_id,
    ciudad="CABA",
    categoria="Música en vivo",
    precio=150,
    imagen=None,
    capacidad=100,
    modalidad="numerada",
):
    with SessionLocal.begin() as session:
        evento = Evento(
            nombre=nombre,
            descripcion=descripcion,
            fecha=fecha,
            lugar=lugar,
            organizador_id=organizador_id,
            ciudad=ciudad,
            categoria=categoria,
            precio=precio,
            imagen=imagen,
            capacidad=capacidad,
            modalidad=modalidad,
            estado="borrador"
        )

        session.add(evento)
        session.flush()

        return evento.id


def publicar_evento(evento_id, organizador_id):
    condiciones = [
        Evento.id == evento_id,
        Evento.estado == "borrador",
    ]
    if organizador_id is not None:
        condiciones.append(Evento.organizador_id == organizador_id)

    with SessionLocal.begin() as session:
        resultado = session.execute(
            update(Evento)
            .where(*condiciones)
            .values(estado="publicado")
        )

        return resultado.rowcount == 1


def eliminar_evento_borrador(evento_id, organizador_id):
    condiciones = [
        Evento.id == evento_id,
        Evento.estado == "borrador",
    ]
    if organizador_id is not None:
        condiciones.append(Evento.organizador_id == organizador_id)

    with SessionLocal.begin() as session:
        resultado = session.execute(
            delete(Evento).where(*condiciones)
        )

        return resultado.rowcount == 1


def consultar_eventos_del_organizador(organizador_id):
    with SessionLocal() as session:
        eventos = session.execute(
            select(Evento)
            .where(Evento.organizador_id == organizador_id)
            .order_by(Evento.fecha.asc(), Evento.id.asc())
        ).scalars().all()

        return [
            {
                "id": evento.id,
                "nombre": evento.nombre,
                "descripcion": evento.descripcion,
                "fecha": evento.fecha,
                "lugar": evento.lugar,
                "ciudad": evento.ciudad,
                "categoria": evento.categoria,
                "precio": float(evento.precio),
                "imagen": evento.imagen,
                "capacidad": evento.capacidad,
                "modalidad": evento.modalidad,
                "organizador_id": evento.organizador_id,
                "estado": evento.estado,
            }
            for evento in eventos
        ]


def contar_eventos_del_organizador(organizador_id):
    with SessionLocal() as session:
        return session.scalar(
            select(func.count()).select_from(Evento).where(
                Evento.organizador_id == organizador_id
            )
        )


def preparar_eliminacion(evento_id, propietario):
    with SessionLocal.begin() as session:
        e = session.execute(select(Evento).where(Evento.id == evento_id).with_for_update()).scalar_one_or_none()
        if e is None: return None
        if propietario is not None and e.organizador_id != propietario: raise PermissionError("El evento pertenece a otro organizador")
        if e.estado in ("borrador", "publicado"): e.estado = "eliminando_" + e.estado
        if e.estado not in ("eliminando_borrador", "eliminando_publicado"): raise ValueError("Estado no válido para eliminar")
        return e.estado

def finalizar_eliminacion(evento_id, estado, restaurar=False):
    with SessionLocal.begin() as session:
        e = session.execute(select(Evento).where(Evento.id == evento_id).with_for_update()).scalar_one_or_none()
        if e is None or e.estado != estado: return
        if restaurar: e.estado = estado.removeprefix("eliminando_")
        else: session.delete(e)


def preparar_cancelacion(evento_id):
    with SessionLocal.begin() as session:
        e = session.execute(
            select(Evento).where(
                Evento.id == evento_id
            ).with_for_update()
        ).scalar_one_or_none()

        if e is None:
            return None

        if e.estado in ("cancelando", "cancelado"):
            return e.estado

        if e.estado not in ("borrador", "publicado"):
            raise ValueError("Estado no valido para cancelar")

        e.estado = "cancelando"
        return e.estado


def finalizar_cancelacion(evento_id):
    with SessionLocal.begin() as session:
        e = session.execute(
            select(Evento).where(
                Evento.id == evento_id
            ).with_for_update()
        ).scalar_one_or_none()

        if e is None:
            raise LookupError("Evento no encontrado")

        if e.estado == "cancelado":
            return e.estado

        if e.estado != "cancelando":
            raise ValueError("Estado no valido para finalizar cancelacion")

        e.estado = "cancelado"
        return e.estado
