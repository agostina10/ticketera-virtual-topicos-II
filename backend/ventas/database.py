import os

from sqlalchemy import create_engine, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import IntegrityError

from .models import Asiento, Zona


def obtener_ventas_database_url():
    url = os.environ.get("VENTAS_DATABASE_URL")

    if not url:
        raise RuntimeError(
            "Falta configurar VENTAS_DATABASE_URL."
        )

    if make_url(url).get_backend_name() != "postgresql":
        raise RuntimeError(
            "VENTAS_DATABASE_URL debe apuntar a PostgreSQL."
        )

    return url


VENTAS_DATABASE_URL = obtener_ventas_database_url()

engine = create_engine(
    VENTAS_DATABASE_URL,
    pool_pre_ping=True
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False
)


def conectar():
    return engine.connect()


class InventarioConflictError(Exception):
    pass


def _normalizar_inventario(asientos, zonas):
    asientos_normalizados = [nombre.strip() for nombre in asientos]
    zonas_normalizadas = [
        (zona.nombre.strip(), zona.capacidad)
        for zona in zonas
    ]

    if any(not nombre for nombre in asientos_normalizados):
        raise ValueError("Los nombres de asiento no pueden estar vacíos")
    if len(asientos_normalizados) != len(set(asientos_normalizados)):
        raise ValueError("No se permiten asientos duplicados")
    if any(not nombre for nombre, _ in zonas_normalizadas):
        raise ValueError("Los nombres de zona no pueden estar vacíos")
    if len({nombre for nombre, _ in zonas_normalizadas}) != len(zonas_normalizadas):
        raise ValueError("No se permiten zonas duplicadas")
    if not asientos_normalizados and not zonas_normalizadas:
        raise ValueError("El inventario debe incluir asientos o zonas")

    return asientos_normalizados, zonas_normalizadas


def _inventario_coincide(session, evento_id, asientos, zonas):
    asientos_existentes = session.execute(
        select(Asiento.nombre).where(Asiento.evento_id == evento_id)
    ).scalars().all()
    zonas_existentes = session.execute(
        select(Zona.nombre, Zona.disponibilidad_total)
        .where(Zona.evento_id == evento_id)
    ).all()

    if not asientos_existentes and not zonas_existentes:
        return False

    return (
        sorted(asientos_existentes) == sorted(asientos)
        and sorted(
            (zona.nombre, zona.disponibilidad_total)
            for zona in zonas_existentes
        ) == sorted(zonas)
    )


def registrar_inventario_evento(evento_id, asientos, zonas):
    asientos_normalizados, zonas_normalizadas = _normalizar_inventario(
        asientos,
        zonas,
    )

    try:
        with SessionLocal.begin() as session:
            if _inventario_coincide(
                session,
                evento_id,
                asientos_normalizados,
                zonas_normalizadas,
            ):
                return "idempotente"

            asientos_existentes = session.execute(
                select(Asiento.id).where(Asiento.evento_id == evento_id)
            ).first()
            zonas_existentes = session.execute(
                select(Zona.id).where(Zona.evento_id == evento_id)
            ).first()
            if asientos_existentes or zonas_existentes:
                raise InventarioConflictError(
                    "El inventario existente tiene contenido diferente"
                )

            for nombre in asientos_normalizados:
                session.add(
                    Asiento(
                        evento_id=evento_id,
                        nombre=nombre,
                        estado="disponible",
                    )
                )

            for nombre, capacidad in zonas_normalizadas:
                session.add(
                    Zona(
                        evento_id=evento_id,
                        nombre=nombre,
                        disponibilidad_total=capacidad,
                        disponible=capacidad,
                    )
                )
    except IntegrityError as error:
        with SessionLocal() as session:
            if _inventario_coincide(
                session,
                evento_id,
                asientos_normalizados,
                zonas_normalizadas,
            ):
                return "idempotente"
        raise InventarioConflictError(
            "El inventario del evento ya existe con contenido diferente"
        ) from error

    return "creado"


def consultar_inventario_disponible(evento_id):
    with SessionLocal() as session:
        asiento = session.execute(
            select(Asiento.id)
            .where(
                Asiento.evento_id == evento_id,
                Asiento.estado == "disponible",
            )
            .limit(1)
        ).first()
        zona = session.execute(
            select(Zona.id)
            .where(
                Zona.evento_id == evento_id,
                Zona.disponible > 0,
            )
            .limit(1)
        ).first()

        return asiento is not None or zona is not None


def consultar_disponibilidad_eventos(evento_ids):
    ids = set(evento_ids)
    if not ids:
        return {}

    with SessionLocal() as session:
        eventos_con_asientos = set(session.scalars(
            select(Asiento.evento_id)
            .where(
                Asiento.evento_id.in_(ids),
                Asiento.estado == "disponible",
            )
            .distinct()
        ).all())
        eventos_con_zonas = set(session.scalars(
            select(Zona.evento_id)
            .where(
                Zona.evento_id.in_(ids),
                Zona.disponible > 0,
            )
            .distinct()
        ).all())

    return {
        evento_id: evento_id in eventos_con_asientos or evento_id in eventos_con_zonas
        for evento_id in ids
    }


def consultar_inventario_evento(evento_id):
    with SessionLocal() as session:
        asientos = session.execute(
            select(Asiento.id, Asiento.nombre, Asiento.estado)
            .where(Asiento.evento_id == evento_id)
            .order_by(Asiento.nombre.asc())
        ).all()
        zonas = session.execute(
            select(
                Zona.id,
                Zona.nombre,
                Zona.disponibilidad_total,
                Zona.disponible,
            )
            .where(Zona.evento_id == evento_id)
            .order_by(Zona.nombre.asc())
        ).all()

        return {
            "evento_id": evento_id,
            "asientos": [
                {"id": fila.id, "nombre": fila.nombre, "estado": fila.estado}
                for fila in asientos
            ],
            "zonas": [
                {
                    "id": fila.id,
                    "nombre": fila.nombre,
                    "capacidad": fila.disponibilidad_total,
                    "disponible": fila.disponible,
                }
                for fila in zonas
            ],
        }


def consultar_compras_cliente(cliente_id):
    from .models import Compra

    with SessionLocal() as session:
        compras = session.execute(
            select(Compra)
            .where(Compra.cliente_id == cliente_id)
            .order_by(Compra.id.desc())
        ).scalars().all()

        return [
            {
                "id": compra.id,
                "evento_id": compra.evento_id,
                "tipo": compra.tipo,
                "asiento_id": compra.asiento_id,
                "zona_id": compra.zona_id,
                "operation_id": compra.operation_id,
            }
            for compra in compras
        ]