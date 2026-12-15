import os
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import create_engine, func, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import IntegrityError

from .models import Asiento, Compra, Devolucion, DevolucionCompra, Zona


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


class DevolucionConflictError(Exception):
    pass


def _a_utc(instante):
    if instante.tzinfo is None:
        return instante.replace(tzinfo=timezone.utc)
    return instante.astimezone(timezone.utc)


def _serializar_devolucion(devolucion, compra_ids, evento_id=None, entradas=None):
    return {
        "id": devolucion.id,
        "cliente_id": devolucion.cliente_id,
        "operation_id": devolucion.operation_id,
        "estado": devolucion.estado,
        "motivo_solicitud": devolucion.motivo_solicitud,
        "compra_ids": compra_ids,
        "evento_id": evento_id,
        "entradas": entradas or [],
        "solicitada_en": (
            devolucion.solicitada_en.isoformat()
            if devolucion.solicitada_en is not None else None
        ),
        "administrador_id": devolucion.administrador_id,
        "motivo_decision": devolucion.motivo_decision,
        "decidida_en": (
            devolucion.decidida_en.isoformat()
            if devolucion.decidida_en is not None else None
        ),
        "reintegro_simulado": (
            float(devolucion.reintegro_simulado)
            if devolucion.reintegro_simulado is not None else None
        ),
    }


def consultar_evento_de_compras_cliente(cliente_id, compra_ids):
    with SessionLocal() as session:
        eventos = session.scalars(
            select(Compra.evento_id).where(
                Compra.id.in_(compra_ids),
                Compra.cliente_id == cliente_id,
            ).distinct()
        ).all()
    if len(eventos) != 1:
        raise LookupError("Las entradas no pertenecen a una misma compra propia")
    return eventos[0]


def consultar_compras_administrativas(cliente_id):
    return consultar_compras_cliente(cliente_id)


def contar_compras_cliente(cliente_id):
    with SessionLocal() as session:
        return session.scalar(
            select(func.count()).select_from(Compra).where(
                Compra.cliente_id == cliente_id
            )
        )


def solicitar_devolucion(
    cliente_id,
    operation_id,
    compra_ids,
    motivo,
    inicio_evento,
    ahora=None,
):
    ahora = _a_utc(ahora or datetime.now(timezone.utc))
    inicio_evento = _a_utc(inicio_evento)
    if inicio_evento - ahora < timedelta(hours=24):
        raise ValueError("La devolución debe solicitarse con al menos 24 horas de anticipación")

    try:
        with SessionLocal.begin() as session:
            evento_ids = session.scalars(
                select(Compra.evento_id)
                .where(
                    Compra.id.in_(compra_ids),
                    Compra.cliente_id == cliente_id,
                )
                .distinct()
            ).all()

            if len(evento_ids) != 1:
                raise LookupError("Entradas invalidas para devolucion")

            session.execute(
                text("SELECT pg_advisory_xact_lock(74103, :evento_id)"),
                {"evento_id": evento_ids[0]},
            )

            cancelacion = session.execute(
                text("""
                    SELECT estado
                    FROM cancelaciones_evento
                    WHERE evento_id = :evento_id
                """),
                {"evento_id": evento_ids[0]},
            ).scalar_one_or_none()
            
            if cancelacion is not None:
                raise DevolucionConflictError(
                    "El evento esta en proceso de cancelacion o cancelado"
                )

            existente = session.execute(
                select(Devolucion)
                .where(
                    Devolucion.cliente_id == cliente_id,
                    Devolucion.operation_id == operation_id,
                )
                .with_for_update()
            ).scalar_one_or_none()
            if existente is not None:
                lineas = session.scalars(
                    select(DevolucionCompra.compra_id)
                    .where(DevolucionCompra.devolucion_id == existente.id)
                    .order_by(DevolucionCompra.compra_id)
                ).all()
                if sorted(lineas) != sorted(compra_ids) or existente.motivo_solicitud != motivo:
                    raise DevolucionConflictError(
                        "operation_id ya fue utilizado con datos diferentes"
                    )
                return "idempotente", _serializar_devolucion(existente, lineas)

            compras = session.scalars(
                select(Compra)
                .where(Compra.id.in_(compra_ids))
                .order_by(Compra.id)
                .with_for_update()
            ).all()
            if len(compras) != len(compra_ids):
                raise LookupError("Una o más entradas no existen")
            if any(compra.cliente_id != cliente_id for compra in compras):
                raise LookupError("No puede solicitar devoluciones de compras ajenas")
            if any(not compra.activa for compra in compras):
                raise DevolucionConflictError("Una o más entradas ya no están activas")
            if len({compra.evento_id for compra in compras}) != 1:
                raise ValueError("Las entradas deben pertenecer al mismo evento")
            if len({compra.operacion_id for compra in compras}) != 1:
                raise ValueError("Las entradas deben pertenecer a la misma compra agrupada")

            devolucion = Devolucion(
                cliente_id=cliente_id,
                operation_id=operation_id,
                estado="pendiente",
                motivo_solicitud=motivo,
                solicitada_en=ahora,
            )
            session.add(devolucion)
            session.flush()
            for compra in compras:
                session.add(DevolucionCompra(
                    devolucion_id=devolucion.id,
                    compra_id=compra.id,
                    estado="pendiente",
                ))
            return "creada", _serializar_devolucion(
                devolucion,
                [compra.id for compra in compras],
            )
    except IntegrityError as error:
        raise DevolucionConflictError(
            "Una o más entradas ya tienen una devolución pendiente o aprobada"
        ) from error


def decidir_devolucion(devolucion_id, administrador_id, decision, motivo, ahora=None):
    ahora = _a_utc(ahora or datetime.now(timezone.utc))
    with SessionLocal.begin() as session:
        evento_ids = session.scalars(
            select(Compra.evento_id)
            .join(
                DevolucionCompra,
                DevolucionCompra.compra_id == Compra.id,
            )
            .where(
                DevolucionCompra.devolucion_id == devolucion_id
            )
            .distinct()
        ).all()

        if len(evento_ids) != 1:
            raise LookupError("Solicitud de devolucion invalida")

        session.execute(
            text("SELECT pg_advisory_xact_lock(74103, :evento_id)"),
            {"evento_id": evento_ids[0]},
        )

        cancelacion = session.execute(
            text("""
                SELECT estado
                FROM cancelaciones_evento
                WHERE evento_id = :evento_id
            """),
            {"evento_id": evento_ids[0]},
        ).scalar_one_or_none()
        
        if cancelacion is not None:
            raise DevolucionConflictError(
                "El evento esta en proceso de cancelacion o cancelado"
            )

        devolucion = session.execute(
            select(Devolucion)
            .where(Devolucion.id == devolucion_id)
            .with_for_update()
        ).scalar_one_or_none()
        if devolucion is None:
            raise LookupError("Solicitud de devolución no encontrada")
        if devolucion.estado != "pendiente":
            raise DevolucionConflictError("La solicitud de devolución ya fue resuelta")

        lineas = session.scalars(
            select(DevolucionCompra)
            .where(DevolucionCompra.devolucion_id == devolucion_id)
            .with_for_update()
        ).all()
        compras = session.scalars(
            select(Compra)
            .where(Compra.id.in_([linea.compra_id for linea in lineas]))
            .order_by(Compra.id)
            .with_for_update()
        ).all()
        if len(compras) != len(lineas) or any(not compra.activa for compra in compras):
            raise DevolucionConflictError("Las entradas ya no están disponibles para devolución")

        devolucion.administrador_id = administrador_id
        devolucion.motivo_decision = motivo
        devolucion.decidida_en = ahora
        devolucion.estado = decision
        if decision == "rechazada":
            for linea in lineas:
                linea.estado = "rechazada"
            return _serializar_devolucion(devolucion, [compra.id for compra in compras])

        reintegro = Decimal("0")
        for compra in compras:
            if compra.precio_unitario is None:
                raise DevolucionConflictError("La entrada no tiene precio histórico para reintegrar")
            reintegro += calcular_importe_reintegrable(session, compra)
            if compra.tipo == "numerada":
                asiento = session.execute(
                    select(Asiento)
                    .where(Asiento.id == compra.asiento_id)
                    .with_for_update()
                ).scalar_one_or_none()
                if asiento is None or asiento.estado != "vendido":
                    raise DevolucionConflictError("El asiento no puede restaurarse")
                asiento.estado = "disponible"
            else:
                zona = session.execute(
                    select(Zona)
                    .where(Zona.id == compra.zona_id)
                    .with_for_update()
                ).scalar_one_or_none()
                if zona is None or zona.disponible >= zona.disponibilidad_total:
                    raise DevolucionConflictError("La zona no puede restaurarse")
                zona.disponible += 1
            compra.activa = False

        devolucion.reintegro_simulado = reintegro

        if reintegro > 0:
            registrar_movimiento_saldo(
                session,
                devolucion.cliente_id,
                "acreditacion",
                reintegro,
                f"Reintegro por devolucion {devolucion.id}",
                f"devolucion:{devolucion.id}",
            )
        for linea in lineas:
            linea.estado = "aprobada"
        return _serializar_devolucion(devolucion, [compra.id for compra in compras])


def consultar_devoluciones_cliente(cliente_id):
    with SessionLocal() as session:
        devoluciones = session.scalars(
            select(Devolucion)
            .where(Devolucion.cliente_id == cliente_id)
            .order_by(Devolucion.id.desc())
        ).all()
        return [
            _serializar_devolucion(
                devolucion,
                session.scalars(
                    select(DevolucionCompra.compra_id)
                    .where(DevolucionCompra.devolucion_id == devolucion.id)
                    .order_by(DevolucionCompra.compra_id)
                ).all(),
            )
            for devolucion in devoluciones
        ]


def consultar_devoluciones_pendientes():
    with SessionLocal() as session:
        devoluciones = session.scalars(
            select(Devolucion)
            .order_by(Devolucion.solicitada_en.asc(), Devolucion.id.asc())
        ).all()
        resultado = []
        for devolucion in devoluciones:
            compras = session.execute(
                select(
                    Compra.id,
                    Compra.evento_id,
                    Compra.tipo,
                    Compra.asiento_id,
                    Compra.zona_id,
                    Compra.precio_unitario,
                    Asiento.fila,
                    Asiento.posicion,
                    Zona.nombre,
                )
                .join(
                    DevolucionCompra,
                    DevolucionCompra.compra_id == Compra.id,
                )
                .outerjoin(Asiento, Compra.asiento_id == Asiento.id)
                .outerjoin(Zona, Compra.zona_id == Zona.id)
                .where(DevolucionCompra.devolucion_id == devolucion.id)
                .order_by(Compra.id)
            ).all()
            entradas = [
                {
                    "compra_id": compra_id,
                    "tipo": tipo,
                    "descripcion": (
                        f"{fila}{posicion}"
                        if fila is not None and posicion is not None
                        else zona_nombre or f"Entrada {compra_id}"
                    ),
                    "precio_unitario": (
                        float(precio_unitario)
                        if precio_unitario is not None else None
                    ),
                }
                for (
                    compra_id,
                    _evento_id,
                    tipo,
                    _asiento_id,
                    _zona_id,
                    precio_unitario,
                    fila,
                    posicion,
                    zona_nombre,
                ) in compras
            ]
            serializada = _serializar_devolucion(
                devolucion,
                [compra_id for compra_id, *_ in compras],
                compras[0][1] if compras else None,
                entradas,
            )
            if serializada["reintegro_simulado"] is None:
                serializada["reintegro_simulado"] = float(sum(
                    Decimal(str(entrada["precio_unitario"]))
                    for entrada in entradas
                    if entrada["precio_unitario"] is not None
                ))
            resultado.append(serializada)
        return resultado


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
                OperacionCompra.saldo_aplicado,
                OperacionCompra.medio_pago,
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

        pendientes = {}
        abonados = {}

        for compra, _, total, saldo, medio, _, _, _ in compras:
            if compra.precio_unitario is None:
                abonados[compra.id] = None
                pendientes[compra.id] = None
                continue

            abonado = calcular_importe_reintegrable(session, compra)
            abonados[compra.id] = float(abonado)

            pendientes[compra.id] = (
                float(Decimal(str(compra.precio_unitario)) - abonado)
                if compra.activa and medio == "efectivo"
                else 0.0
            )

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
                "activa": compra.activa,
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
                "saldo_aplicado": float(saldo_aplicado or 0),
                "medio_pago": medio_pago,
                "importe_abonado": abonados[compra.id],
                "importe_pendiente": pendientes[compra.id],
                "estado_pago": (
                    "entrada_no_vigente" if not compra.activa
                    else "pendiente_boleteria" if medio_pago == "efectivo"
                    else "confirmado_simulado" if medio_pago
                    else "no_registrado"
                ),
                "devolucion": _devolucion_de_compra(session, compra.id),
            }
            for compra, fecha_compra, total, saldo_aplicado, medio_pago, fila, posicion, zona_nombre in compras
        ]


def _devolucion_de_compra(session, compra_id):
    fila = session.execute(
        select(Devolucion, DevolucionCompra)
        .join(
            DevolucionCompra,
            DevolucionCompra.devolucion_id == Devolucion.id,
        )
        .where(DevolucionCompra.compra_id == compra_id)
        .order_by(Devolucion.id.desc())
        .limit(1)
    ).first()
    if fila is None:
        return None
    devolucion, _ = fila
    return {
        "id": devolucion.id,
        "estado": devolucion.estado,
        "reintegro_simulado": (
            float(devolucion.reintegro_simulado)
            if devolucion.reintegro_simulado is not None else None
        ),
    }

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


def bloquear_saldo_cliente(session, cliente_id):
    ahora = datetime.now(timezone.utc)

    session.execute(
        text("""
            INSERT INTO saldos_clientes
                (cliente_id, saldo, actualizado_en)
            VALUES (:cliente_id, 0, :ahora)
            ON CONFLICT (cliente_id) DO NOTHING
        """),
        {"cliente_id": cliente_id, "ahora": ahora},
    )

    return session.execute(
        text("""
            SELECT saldo FROM saldos_clientes
            WHERE cliente_id = :cliente_id
            FOR UPDATE
        """),
        {"cliente_id": cliente_id},
    ).scalar_one()


def registrar_movimiento_saldo(
    session, cliente_id, tipo, importe, concepto, referencia
):
    importe = Decimal(str(importe))

    if not importe.is_finite() or importe <= 0:
        raise ValueError("Importe invalido")

    if importe != importe.quantize(Decimal("0.01")):
        raise ValueError("Importe con precision invalida")

    if tipo not in ("acreditacion", "consumo"):
        raise ValueError("Tipo de movimiento invalido")

    saldo = bloquear_saldo_cliente(session, cliente_id)

    existente = session.execute(
        text("""
            SELECT tipo, importe, concepto
            FROM movimientos_saldo
            WHERE cliente_id = :cliente_id
              AND referencia = :referencia
        """),
        {
            "cliente_id": cliente_id,
            "referencia": referencia,
        },
    ).mappings().one_or_none()

    if existente is not None:
        if (
            existente["tipo"] != tipo
            or existente["importe"] != importe
            or existente["concepto"] != concepto
        ):
            raise ValueError("Referencia de movimiento incompatible")
        return saldo

    nuevo_saldo = (
        saldo + importe
        if tipo == "acreditacion"
        else saldo - importe
    )

    if nuevo_saldo < 0:
        raise ValueError("Saldo insuficiente")

    ahora = datetime.now(timezone.utc)

    session.execute(
        text("""
            UPDATE saldos_clientes
            SET saldo = :saldo, actualizado_en = :ahora
            WHERE cliente_id = :cliente_id
        """),
        {
            "saldo": nuevo_saldo,
            "ahora": ahora,
            "cliente_id": cliente_id,
        },
    )

    session.execute(
        text("""
            INSERT INTO movimientos_saldo
                (cliente_id, tipo, importe, concepto, referencia, fecha)
            VALUES
                (:cliente_id, :tipo, :importe, :concepto, :referencia, :fecha)
        """),
        {
            "cliente_id": cliente_id,
            "tipo": tipo,
            "importe": importe,
            "concepto": concepto,
            "referencia": referencia,
            "fecha": ahora,
        },
    )

    return nuevo_saldo


def consultar_saldo_cliente(cliente_id):
    with SessionLocal() as session:
        saldo = session.execute(
            text("""
                SELECT saldo
                FROM saldos_clientes
                WHERE cliente_id = :cliente_id
            """),
            {"cliente_id": cliente_id},
        ).scalar_one_or_none()

        movimientos = session.execute(
            text("""
                SELECT id, tipo, importe, concepto, fecha
                FROM movimientos_saldo
                WHERE cliente_id = :cliente_id
                ORDER BY fecha DESC, id DESC
            """),
            {"cliente_id": cliente_id},
        ).mappings().all()

        return {
            "cliente_id": cliente_id,
            "saldo": float(
                saldo if saldo is not None else Decimal("0.00")
            ),
            "moneda": "ARS",
            "movimientos": [
                {
                    "id": movimiento["id"],
                    "tipo": movimiento["tipo"],
                    "importe": float(movimiento["importe"]),
                    "concepto": movimiento["concepto"],
                    "fecha": movimiento["fecha"].isoformat(),
                }
                for movimiento in movimientos
            ],
        }


def registrar_cancelacion_pendiente(evento_id, administrador_id):
    with SessionLocal.begin() as session:
        for bloqueo in (74103, 74104):
            session.execute(
                text("SELECT pg_advisory_xact_lock(:bloqueo, :evento_id)"),
                {"bloqueo": bloqueo, "evento_id": evento_id},
            )

        session.execute(
            text("""
                INSERT INTO cancelaciones_evento (
                    evento_id, administrador_id, fecha,
                    estado, total_reintegrado, entradas_reintegradas
                )
                VALUES (
                    :evento_id, :administrador_id, CURRENT_TIMESTAMP,
                    'pendiente', 0, 0
                )
                ON CONFLICT (evento_id) DO NOTHING
            """),
            {
                "evento_id": evento_id,
                "administrador_id": administrador_id,
            },
        )


def reintegrar_evento_cancelado(evento_id, administrador_id):
    registrar_cancelacion_pendiente(evento_id, administrador_id)
    ahora = datetime.now(timezone.utc)

    with SessionLocal.begin() as session:
        session.execute(
            text("SELECT pg_advisory_xact_lock(74103, :evento_id)"),
            {"evento_id": evento_id},
        )

        session.execute(
            text("SELECT pg_advisory_xact_lock(74104, :evento_id)"),
            {"evento_id": evento_id},
        )

        existente = session.execute(
            text("""
                SELECT estado, total_reintegrado, entradas_reintegradas
                FROM cancelaciones_evento
                WHERE evento_id = :evento_id
            """),
            {"evento_id": evento_id},
        ).mappings().one_or_none()

        if existente is not None and existente["estado"] == "completada":
            return {
                "evento_id": evento_id,
                "total_reintegrado": float(existente["total_reintegrado"]),
                "entradas_reintegradas": existente["entradas_reintegradas"],
                "idempotente": True,
            }

        compras = session.scalars(
            select(Compra)
            .where(
                Compra.evento_id == evento_id,
                Compra.activa.is_(True),
            )
            .order_by(Compra.id)
            .with_for_update()
        ).all()

        reintegros = {}

        for compra in compras:
            if compra.precio_unitario is None:
                raise DevolucionConflictError(
                    "Existe una entrada sin precio historico"
                )

            importe = calcular_importe_reintegrable(session, compra)

            reintegros[compra.cliente_id] = (
                reintegros.get(compra.cliente_id, Decimal("0.00"))
                + importe
            )

        for cliente_id in sorted(reintegros):
            importe = reintegros[cliente_id]

            if importe > 0:
                registrar_movimiento_saldo(
                    session,
                    cliente_id,
                    "acreditacion",
                    importe,
                    f"Reintegro por cancelacion del evento {evento_id}",
                    f"cancelacion:{evento_id}",
                )

        for compra in compras:
            if compra.tipo == "numerada":
                asiento = session.execute(
                    select(Asiento)
                    .where(Asiento.id == compra.asiento_id)
                    .with_for_update()
                ).scalar_one_or_none()

                if asiento is None or asiento.estado != "vendido":
                    raise DevolucionConflictError(
                        "No se puede restaurar el asiento"
                    )

                asiento.estado = "disponible"

            else:
                zona = session.execute(
                    select(Zona)
                    .where(Zona.id == compra.zona_id)
                    .with_for_update()
                ).scalar_one_or_none()

                if zona is None or zona.disponible >= zona.disponibilidad_total:
                    raise DevolucionConflictError(
                        "No se puede restaurar el cupo"
                    )

                zona.disponible += 1

            compra.activa = False

        pendientes = session.scalars(
            select(Devolucion)
            .join(
                DevolucionCompra,
                DevolucionCompra.devolucion_id == Devolucion.id,
            )
            .join(
                Compra,
                Compra.id == DevolucionCompra.compra_id,
            )
            .where(
                Compra.evento_id == evento_id,
                Devolucion.estado == "pendiente",
            )
        ).unique().all()

        compras_por_id = {compra.id: compra for compra in compras}

        for devolucion in pendientes:
            lineas = session.scalars(
                select(DevolucionCompra).where(
                    DevolucionCompra.devolucion_id == devolucion.id
                )
            ).all()

            if any(linea.compra_id not in compras_por_id for linea in lineas):
                raise DevolucionConflictError(
                    "Solicitud pendiente con entradas inconsistentes"
                )

            devolucion.estado = "aprobada"
            devolucion.administrador_id = administrador_id
            devolucion.decidida_en = ahora
            devolucion.motivo_decision = (
                "Reintegro realizado por cancelacion del evento"
            )
            devolucion.reintegro_simulado = sum(
                (
                    calcular_importe_reintegrable(session, compras_por_id[linea.compra_id])
                    for linea in lineas
                ),
                Decimal("0.00"),
            )

            for linea in lineas:
                linea.estado = "aprobada"

        session.execute(
            text("""
                UPDATE configuraciones_cola_evento
                SET habilitada = FALSE
                WHERE evento_id = :evento_id
            """),
            {"evento_id": evento_id},
        )

        session.execute(
            text("""
                UPDATE solicitudes_cola_evento
                SET estado = 'cancelado',
                    finalizada_en = :ahora
                WHERE evento_id = :evento_id
                  AND estado IN (
                      'esperando', 'habilitado', 'comprando'
                  )
            """),
            {"evento_id": evento_id, "ahora": ahora},
        )

        total = sum(reintegros.values(), Decimal("0.00"))

        session.execute(
            text("""
                UPDATE cancelaciones_evento
                SET estado = 'completada',
                    administrador_id = :administrador_id,
                    fecha = :fecha,
                    total_reintegrado = :total,
                    entradas_reintegradas = :cantidad
                WHERE evento_id = :evento_id
                  AND estado = 'pendiente'
            """),
            {
                "evento_id": evento_id,
                "administrador_id": administrador_id,
                "fecha": ahora,
                "total": total,
                "cantidad": len(compras),
            },
        )

        return {
            "evento_id": evento_id,
            "total_reintegrado": float(total),
            "entradas_reintegradas": len(compras),
            "idempotente": False,
        }



def aplicar_saldo_compra(session, cliente_id, operacion_id, total):
    total = Decimal(str(total))

    if not total.is_finite() or total < 0:
        raise ValueError("Total de compra invalido")

    saldo = bloquear_saldo_cliente(session, cliente_id)
    importe = min(saldo, total)

    if importe > 0:
        registrar_movimiento_saldo(
            session,
            cliente_id,
            "consumo",
            importe,
            f"Saldo utilizado en compra {operacion_id}",
            f"compra:{operacion_id}",
        )

    return importe


def calcular_importe_reintegrable(session, compra):
    from .models import OperacionCompra

    if compra.precio_unitario is None:
        raise DevolucionConflictError("Entrada sin precio historico")

    precio = Decimal(str(compra.precio_unitario))

    if compra.operacion_id is None:
        return precio

    operacion = session.get(OperacionCompra, compra.operacion_id)

    if operacion is None:
        raise DevolucionConflictError("Operacion de compra inexistente")

    if operacion.medio_pago != "efectivo":
        return precio

    saldo = Decimal(str(operacion.saldo_aplicado or 0))

    if saldo == 0:
        return Decimal("0.00")

    total = Decimal(str(operacion.total or 0))

    if total <= 0 or saldo > total:
        raise DevolucionConflictError("Importes de compra inconsistentes")

    entradas = session.scalars(
        select(Compra)
        .where(Compra.operacion_id == operacion.id)
        .order_by(Compra.id)
    ).all()

    acumulado = Decimal("0.00")

    for entrada in entradas:
        if entrada.precio_unitario is None:
            raise DevolucionConflictError("Entrada sin precio historico")

        anterior = acumulado
        acumulado += Decimal(str(entrada.precio_unitario))

        if entrada.id == compra.id:
            hasta = (saldo * acumulado / total).quantize(Decimal("0.01"))
            antes = (saldo * anterior / total).quantize(Decimal("0.01"))
            return hasta - antes

    raise DevolucionConflictError("Entrada no encontrada en la operacion")
