import os
from decimal import Decimal

from sqlalchemy import create_engine, func, select, text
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


def _normalizar_inventario(asientos, zonas, asientos_detallados=None):
    asientos_normalizados = [nombre.strip() for nombre in asientos]
    zonas_normalizadas = [
        (
            zona.nombre.strip(),
            zona.capacidad,
            (
                Decimal(str(zona.precio_unitario))
                if zona.precio_unitario is not None
                else None
            ),
        )
        for zona in zonas
    ]

    if any(not nombre for nombre in asientos_normalizados):
        raise ValueError("Los nombres de asiento no pueden estar vacíos")
    if len(asientos_normalizados) != len(set(asientos_normalizados)):
        raise ValueError("No se permiten asientos duplicados")
    if any(not nombre for nombre, _, _ in zonas_normalizadas):
        raise ValueError("Los nombres de zona no pueden estar vacíos")
    if len({nombre for nombre, _, _ in zonas_normalizadas}) != len(zonas_normalizadas):
        raise ValueError("No se permiten zonas duplicadas")
    if any(precio is not None and precio <= 0 for _, _, precio in zonas_normalizadas):
        raise ValueError("El precio unitario de la zona debe ser positivo")
    if asientos_detallados is not None:
        if asientos_normalizados or zonas_normalizadas:
            raise ValueError("No combines asientos configurados con inventario anterior o zonas")
        if not asientos_detallados:
            raise ValueError("Indicá al menos un asiento configurado")
        detalles = []
        for asiento in asientos_detallados:
            nombre = asiento.nombre.strip()
            fila = asiento.fila.strip()
            categoria = asiento.categoria.strip()
            posicion = asiento.posicion
            precio = Decimal(str(asiento.precio_unitario))
            if not nombre or not fila or not categoria or posicion <= 0:
                raise ValueError("Los datos del asiento configurado no son válidos")
            if not precio.is_finite() or precio <= 0 or precio >= Decimal("100000000") or precio != precio.quantize(Decimal("0.01")):
                raise ValueError("El precio del asiento debe ser positivo y válido")
            detalles.append((nombre, fila, posicion, categoria, precio))
        if len({a[0] for a in detalles}) != len(detalles):
            raise ValueError("No se permiten asientos duplicados")
        if len({(a[1], a[2]) for a in detalles}) != len(detalles):
            raise ValueError("No se permiten ubicaciones duplicadas")
        return detalles, zonas_normalizadas

    if not asientos_normalizados and not zonas_normalizadas:
        raise ValueError("El inventario debe incluir asientos o zonas")

    distribucion_demo = _es_distribucion_demo(asientos_normalizados)
    return [
        (nombre, *(_metadatos_asiento(nombre) if distribucion_demo else (None, None, None, None)))
        for nombre in asientos_normalizados
    ], zonas_normalizadas


def _inventario_coincide(session, evento_id, asientos, zonas):
    asientos_existentes = session.execute(
        select(
            Asiento.nombre,
            Asiento.fila,
            Asiento.posicion,
            Asiento.categoria,
            Asiento.precio_unitario,
        ).where(Asiento.evento_id == evento_id)
    ).all()
    zonas_existentes = session.execute(
        select(
            Zona.nombre,
            Zona.disponibilidad_total,
            Zona.precio_unitario,
        )
        .where(Zona.evento_id == evento_id)
    ).all()

    if not asientos_existentes and not zonas_existentes:
        return False

    asientos_esperados = sorted(asientos)
    asientos_actuales = sorted(
        (
            asiento.nombre,
            asiento.fila,
            asiento.posicion,
            asiento.categoria,
            asiento.precio_unitario,
        )
        for asiento in asientos_existentes
    )
    return (
        asientos_actuales == asientos_esperados
        and sorted(
            (zona.nombre, zona.disponibilidad_total, zona.precio_unitario)
            for zona in zonas_existentes
        ) == sorted(zonas)
    )


def _es_distribucion_demo(asientos):
    return set(asientos) == {f"A{numero}" for numero in range(1, 25)} and len(asientos) == 24


def _metadatos_asiento(nombre):
    numero = int(nombre[1:])
    fila = "A" if numero <= 8 else "B" if numero <= 16 else "C"
    posicion = ((numero - 1) % 8) + 1
    categoria, precio = {
        "A": ("preferencial", Decimal("500.00")),
        "B": ("intermedia", Decimal("390.00")),
        "C": ("economica", Decimal("150.00")),
    }[fila]
    return fila, posicion, categoria, precio


def registrar_inventario_evento(evento_id, asientos, zonas, asientos_detallados=None):
    asientos_normalizados, zonas_normalizadas = _normalizar_inventario(
        asientos,
        zonas,
        asientos_detallados,
    )

    try:
        with SessionLocal.begin() as session:
            # Serializa altas de inventario del mismo evento en PostgreSQL.
            if session.get_bind().dialect.name == "postgresql":
                session.execute(
                    text("SELECT pg_advisory_xact_lock(74103, :evento_id)"),
                    {"evento_id": evento_id},
                )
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

            for nombre, fila, posicion, categoria, precio in asientos_normalizados:
                session.add(
                    Asiento(
                        evento_id=evento_id,
                        nombre=nombre,
                        estado="disponible",
                        fila=fila,
                        posicion=posicion,
                        categoria=categoria,
                        precio_unitario=precio,
                    )
                )

            for nombre, capacidad, precio in zonas_normalizadas:
                session.add(
                    Zona(
                        evento_id=evento_id,
                        nombre=nombre,
                        disponibilidad_total=capacidad,
                        disponible=capacidad,
                        precio_unitario=precio,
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
                Asiento.precio_unitario.is_not(None),
            )
            .limit(1)
        ).first()
        zona = session.execute(
            select(Zona.id)
            .where(
                Zona.evento_id == evento_id,
                Zona.disponible > 0,
                Zona.precio_unitario.is_not(None),
            )
            .limit(1)
        ).first()

        return asiento is not None or zona is not None


def consultar_disponibilidad_eventos(evento_ids):
    ids = set(evento_ids)
    if not ids:
        return {}

    with SessionLocal() as session:
        asientos_por_evento = dict(session.execute(
            select(Asiento.evento_id, func.count(Asiento.id))
            .where(
                Asiento.evento_id.in_(ids),
                Asiento.estado == "disponible",
                Asiento.precio_unitario.is_not(None),
                Asiento.precio_unitario > 0,
            )
            .group_by(Asiento.evento_id)
        ).all())
        zonas_por_evento = dict(session.execute(
            select(Zona.evento_id, func.sum(Zona.disponible))
            .where(
                Zona.evento_id.in_(ids),
                Zona.disponible > 0,
                Zona.precio_unitario.is_not(None),
                Zona.precio_unitario > 0,
            )
            .group_by(Zona.evento_id)
        ).all())

    return {
        evento_id: int(asientos_por_evento.get(evento_id, 0))
        + int(zonas_por_evento.get(evento_id, 0))
        for evento_id in ids
    }


def consultar_inventario_evento(evento_id):
    with SessionLocal() as session:
        asientos = session.execute(
            select(
                Asiento.id,
                Asiento.nombre,
                Asiento.estado,
                Asiento.fila,
                Asiento.posicion,
                Asiento.categoria,
                Asiento.precio_unitario,
            )
            .where(Asiento.evento_id == evento_id)
            .order_by(Asiento.nombre.asc())
        ).all()
        zonas = session.execute(
            select(
                Zona.id,
                Zona.nombre,
                Zona.disponibilidad_total,
                Zona.disponible,
                Zona.precio_unitario,
            )
            .where(Zona.evento_id == evento_id)
            .order_by(Zona.nombre.asc())
        ).all()

        return {
            "evento_id": evento_id,
            "asientos": [
                {
                    "id": fila.id,
                    "nombre": fila.nombre,
                    "estado": fila.estado,
                    "fila": fila.fila,
                    "posicion": fila.posicion,
                    "categoria": fila.categoria,
                    "precio_unitario": (
                        float(fila.precio_unitario)
                        if fila.precio_unitario is not None
                        else None
                    ),
                }
                for fila in asientos
            ],
            "zonas": [
                {
                    "id": fila.id,
                    "nombre": fila.nombre,
                    "capacidad": fila.disponibilidad_total,
                    "disponible": fila.disponible,
                    "precio_unitario": (
                        float(fila.precio_unitario)
                        if fila.precio_unitario is not None
                        else None
                    ),
                }
                for fila in zonas
            ],
        }


def consultar_compras_cliente(cliente_id):
    from .models import Asiento, Compra, OperacionCompra, Zona

    with SessionLocal() as session:
        compras = session.execute(
            select(
                Compra,
                OperacionCompra.creada_en,
                OperacionCompra.total,
                Asiento.fila,
                Asiento.posicion,
                Zona.nombre,
            )
            .where(Compra.cliente_id == cliente_id)
            .outerjoin(
                OperacionCompra,
                Compra.operacion_id == OperacionCompra.id,
            )
            .outerjoin(Asiento, Compra.asiento_id == Asiento.id)
            .outerjoin(Zona, Compra.zona_id == Zona.id)
            .order_by(Compra.id.desc())
        ).all()

        return [
            {
                "id": compra.id,
                "evento_id": compra.evento_id,
                "tipo": compra.tipo,
                "asiento_id": compra.asiento_id,
                "asiento_etiqueta": (
                    f"{fila}{posicion}"
                    if fila is not None and posicion is not None
                    else None
                ),
                "zona_id": compra.zona_id,
                "zona_nombre": zona_nombre,
                "operation_id": compra.operation_id,
                "precio_unitario": (
                    float(compra.precio_unitario)
                    if compra.precio_unitario is not None
                    else None
                ),
                "fecha_compra": (
                    fecha_compra.isoformat()
                    if fecha_compra is not None
                    else None
                ),
                "total": float(total) if total is not None else None,
            }
            for compra, fecha_compra, total, fila, posicion, zona_nombre in compras
        ]

def eliminar_inventario_sin_compras(evento_id):
    from sqlalchemy import delete
    from .models import Compra, OperacionCompra
    with SessionLocal.begin() as session:
        if session.get_bind().dialect.name == "postgresql":
            session.execute(text("SELECT pg_advisory_xact_lock(74103, :evento_id)"), {"evento_id": evento_id})
        for modelo in (Compra, OperacionCompra):
            if session.execute(select(modelo.id).where(modelo.evento_id == evento_id).limit(1)).first():
                return False
        session.execute(delete(Asiento).where(Asiento.evento_id == evento_id))
        session.execute(delete(Zona).where(Zona.evento_id == evento_id))
        return True
