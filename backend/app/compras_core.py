import hashlib
import json
import logging
from decimal import Decimal

from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

logger = logging.getLogger("uvicorn.error").getChild("ventas.compras_core")

def _buscar_replay(
    session,
    cliente_id,
    operation_id,
    evento_id,
    asiento_id,
    zona_id,
):
    existente = session.execute(
        text("""
            SELECT id, evento_id, tipo, asiento_id, zona_id, operation_id
            FROM compras
            WHERE cliente_id = :cliente_id
            AND operation_id = :operation_id
        """),
        {
            "cliente_id": cliente_id,
            "operation_id": operation_id,
        },
    ).mappings().first()

    if existente is None:
        return None

    datos_coinciden = (
        existente["evento_id"] == evento_id
        and (
            (
                asiento_id is not None
                and existente["tipo"] == "numerada"
                and existente["asiento_id"] == asiento_id
            )
            or (
                zona_id is not None
                and existente["tipo"] == "no_numerada"
                and existente["zona_id"] == zona_id
            )
        )
    )
    if not datos_coinciden:
        raise ValueError(
            "operation_id ya fue utilizado con datos diferentes"
        )

    resultado = dict(existente)
    resultado["idempotente"] = True
    return "idempotente", resultado


def procesar_compra(
    session_factory,
    cliente_id,
    operation_id,
    evento_id,
    asiento_id=None,
    zona_id=None,
    validar_evento=None,
    exigir_precio_persistido=False,
):
    if (asiento_id is None) == (zona_id is None):
        raise ValueError(
            "Debe indicar un asiento o una zona, pero no ambos"
        )

    try:
        with session_factory.begin() as session:
            replay = _buscar_replay(
                session,
                cliente_id,
                operation_id,
                evento_id,
                asiento_id,
                zona_id,
            )
            if replay is not None:
                return replay

            if validar_evento is not None:
                validar_evento(session, evento_id)

            precio_unitario = None
            if asiento_id is not None:

                session.execute(
                    text("""
                        SELECT id
                        FROM asientos
                        WHERE id = :asiento_id
                        AND evento_id = :evento_id
                        FOR UPDATE
                    """),
                    {
                        "asiento_id": asiento_id,
                        "evento_id": evento_id
                    }
                )

                if exigir_precio_persistido:
                    asiento = session.execute(
                        text("""
                            SELECT precio_unitario
                            FROM asientos
                            WHERE id = :asiento_id
                            AND evento_id = :evento_id
                            FOR UPDATE
                        """),
                        {
                            "asiento_id": asiento_id,
                            "evento_id": evento_id,
                        },
                    ).mappings().first()
                    if (
                        asiento is not None
                        and asiento["precio_unitario"] is None
                    ):
                        raise LookupError(
                            "El asiento no tiene precio asignado"
                        )
                    if asiento is not None:
                        precio_unitario = asiento["precio_unitario"]

                actualizacion = session.execute(
                    text("""
                        UPDATE asientos
                        SET estado = 'vendido'
                        WHERE id = :asiento_id
                        AND evento_id = :evento_id
                        AND estado = 'disponible'
                    """),
                    {
                        "asiento_id": asiento_id,
                        "evento_id": evento_id
                    }
                )

                if actualizacion.rowcount != 1:
                    replay = _buscar_replay(
                        session,
                        cliente_id,
                        operation_id,
                        evento_id,
                        asiento_id,
                        zona_id,
                    )
                    if replay is not None:
                        return replay
                    raise LookupError("El asiento no está disponible")

                tipo = "numerada"
                asiento = asiento_id
                zona = None

            else:

                session.execute(
                    text("""
                        SELECT id
                        FROM zonas
                        WHERE id = :zona_id
                        AND evento_id = :evento_id
                        FOR UPDATE
                    """),
                    {
                        "zona_id": zona_id,
                        "evento_id": evento_id
                    }
                )

                if exigir_precio_persistido:
                    zona_existente = session.execute(
                        text("""
                            SELECT precio_unitario
                            FROM zonas
                            WHERE id = :zona_id
                            AND evento_id = :evento_id
                            FOR UPDATE
                        """),
                        {
                            "zona_id": zona_id,
                            "evento_id": evento_id,
                        },
                    ).mappings().first()
                    if (
                        zona_existente is not None
                        and zona_existente["precio_unitario"] is None
                    ):
                        raise LookupError(
                            "La zona no tiene precio asignado"
                        )
                    if zona_existente is not None:
                        precio_unitario = zona_existente["precio_unitario"]

                actualizacion = session.execute(
                    text("""
                        UPDATE zonas
                        SET disponible = disponible - 1
                        WHERE id = :zona_id
                        AND evento_id = :evento_id
                        AND disponible > 0
                    """),
                    {
                        "zona_id": zona_id,
                        "evento_id": evento_id
                    }
                )

                if actualizacion.rowcount != 1:
                    replay = _buscar_replay(
                        session,
                        cliente_id,
                        operation_id,
                        evento_id,
                        asiento_id,
                        zona_id,
                    )
                    if replay is not None:
                        return replay
                    raise LookupError(
                        "La zona no tiene disponibilidad"
                    )

                tipo = "no_numerada"
                asiento = None
                zona = zona_id

            if exigir_precio_persistido:
                compra_id = session.execute(
                    text("""
                        INSERT INTO compras (
                            evento_id,
                            cliente_id,
                            tipo,
                            asiento_id,
                            zona_id,
                            operation_id,
                            precio_unitario
                        )
                        VALUES (
                            :evento_id,
                            :cliente_id,
                            :tipo,
                            :asiento_id,
                            :zona_id,
                            :operation_id,
                            :precio_unitario
                        )
                        RETURNING id
                    """),
                    {
                        "evento_id": evento_id,
                        "cliente_id": cliente_id,
                        "tipo": tipo,
                        "asiento_id": asiento,
                        "zona_id": zona,
                        "operation_id": operation_id,
                        "precio_unitario": precio_unitario,
                    }
                ).scalar_one()
            else:
                compra_id = session.execute(
                    text("""
                        INSERT INTO compras (
                            evento_id,
                            cliente_id,
                            tipo,
                            asiento_id,
                            zona_id,
                            operation_id
                        )
                        VALUES (
                            :evento_id,
                            :cliente_id,
                            :tipo,
                            :asiento_id,
                            :zona_id,
                            :operation_id
                        )
                        RETURNING id
                    """),
                    {
                        "evento_id": evento_id,
                        "cliente_id": cliente_id,
                        "tipo": tipo,
                        "asiento_id": asiento,
                        "zona_id": zona,
                        "operation_id": operation_id
                    }
                ).scalar_one()

            resultado = {
                "id": compra_id,
                "evento_id": evento_id,
                "tipo": tipo,
                "asiento_id": asiento,
                "zona_id": zona,
                "operation_id": operation_id,
                "idempotente": False
            }
            if exigir_precio_persistido:
                resultado["precio_unitario"] = float(precio_unitario)

            return "creada", resultado

    except IntegrityError as error:
        with session_factory.begin() as session:
            replay = _buscar_replay(
                session,
                cliente_id,
                operation_id,
                evento_id,
                asiento_id,
                zona_id,
            )
        if replay is not None:
            return replay
        raise ValueError(
            "No se pudo registrar la compra: existe un conflicto de integridad"
        ) from error


def procesar_compra_agrupada(
    session_factory,
    cliente_id,
    operation_id,
    evento_id,
    asiento_ids=None,
    zona_id=None,
    cantidad=None,
    validar_publicacion=None,
    usar_saldo=False,
    aplicar_saldo=None,
    medio_pago="simulado",
):
    logger.info(
        "Compra recibida: cliente_id=%s evento_id=%s "
        "tipo=%s cantidad=%s",
        cliente_id,
        evento_id,
        "numerada" if asiento_ids else "general",
        len(asiento_ids) if asiento_ids else cantidad,
    )
    if bool(asiento_ids) == (zona_id is not None):
        raise ValueError("Debe indicar asientos o una zona, pero no ambos")
    if asiento_ids:
        if cantidad is not None:
            raise ValueError("No se puede combinar asientos con una cantidad")
        if any(asiento_id <= 0 for asiento_id in asiento_ids):
            raise ValueError("Todos los identificadores deben ser positivos")
        if len(set(asiento_ids)) != len(asiento_ids):
            raise ValueError("No se permiten asientos repetidos")
    elif cantidad is None or cantidad <= 0:
        raise ValueError("La cantidad debe ser positiva")

    payload_hash = _hash_payload_compra(
        evento_id,
        asiento_ids,
        zona_id,
        cantidad,
        usar_saldo=usar_saldo,
        medio_pago=medio_pago,
    )
    legacy_hash = None
    if asiento_ids and len(asiento_ids) == 1:
        legacy_payload = (
            f"{evento_id}|numerada|{asiento_ids[0]}|"
        )
        legacy_hash = hashlib.md5(
            legacy_payload.encode("utf-8"),
        ).hexdigest()
    elif zona_id is not None and cantidad == 1:
        legacy_payload = f"{evento_id}|no_numerada||{zona_id}"
        legacy_hash = hashlib.md5(
            legacy_payload.encode("utf-8"),
        ).hexdigest()

    try:
        with session_factory.begin() as session:
            if session.get_bind().dialect.name == "postgresql":
                session.execute(text("SELECT pg_advisory_xact_lock(74103, :evento_id)"), {"evento_id": evento_id})
                if validar_publicacion is not None:
                    validar_publicacion()
                cancelado = session.execute(
                    text("""
                        SELECT evento_id
                        FROM cancelaciones_evento
                        WHERE evento_id = :evento_id
                    """),
                    {"evento_id": evento_id},
                ).scalar_one_or_none()

                if cancelado is not None:
                    raise ValueError("El evento fue cancelado")
            operacion_id = session.execute(
                text("""
                    INSERT INTO operaciones_compra (
                        evento_id,
                        cliente_id,
                        operation_id,
                        payload_hash,
                        creada_en
                    )
                    VALUES (
                        :evento_id,
                        :cliente_id,
                        :operation_id,
                        :payload_hash,
                        CURRENT_TIMESTAMP
                    )
                    ON CONFLICT (cliente_id, operation_id) DO NOTHING
                    RETURNING id
                """),
                {
                    "evento_id": evento_id,
                    "cliente_id": cliente_id,
                    "operation_id": operation_id,
                    "payload_hash": payload_hash,
                },
            ).scalar_one_or_none()

            if operacion_id is None:
                existente = session.execute(
                    text("""
                        SELECT id, evento_id, payload_hash, total, saldo_aplicado, medio_pago
                        FROM operaciones_compra
                        WHERE cliente_id = :cliente_id
                        AND operation_id = :operation_id
                        FOR UPDATE
                    """),
                    {
                        "cliente_id": cliente_id,
                        "operation_id": operation_id,
                    },
                ).mappings().first()
                if existente is None:
                    raise RuntimeError(
                        "La operación duplicada no pudo recuperarse"
                    )
                if existente["payload_hash"] not in (
                    payload_hash,
                    legacy_hash if not usar_saldo and medio_pago == "simulado" else payload_hash,
                ):
                    raise ValueError(
                        "operation_id ya fue utilizado con datos diferentes"
                    )

                detalles = session.execute(
                    text("""
                        SELECT
                            id,
                            evento_id,
                            tipo,
                            asiento_id,
                            zona_id,
                            operation_id,
                            precio_unitario
                        FROM compras
                        WHERE operacion_id = :operacion_id
                        ORDER BY id
                    """),
                    {"operacion_id": existente["id"]},
                ).mappings().all()
                if not detalles:
                    raise RuntimeError(
                        "La operación existente no tiene entradas asociadas"
                    )
                resultado = _formatear_operacion(
                    evento_id,
                    operation_id,
                    detalles,
                    existente["total"],
                    idempotente=True,
                    saldo_aplicado=existente["saldo_aplicado"],
                    medio_pago=existente["medio_pago"],
                )
                return "idempotente", resultado

            compras = []
            if asiento_ids:
                asientos_por_id = {}
                for asiento_id in sorted(asiento_ids):
                    asiento = session.execute(
                        text("""
                            SELECT id, estado, precio_unitario
                            FROM asientos
                            WHERE id = :asiento_id
                            AND evento_id = :evento_id
                            FOR UPDATE
                        """),
                        {
                            "asiento_id": asiento_id,
                            "evento_id": evento_id,
                        },
                    ).mappings().first()
                    if asiento is None:
                        raise LookupError(
                            f"El asiento {asiento_id} no pertenece al evento"
                        )
                    if asiento["estado"] != "disponible":
                        logger.warning(
                            "Compra rechazada: asiento ocupado "
                            "asiento_id=%s evento_id=%s estado=%s",
                            asiento_id,
                            evento_id,
                            asiento["estado"],
                        )
                        raise LookupError(
                            f"El asiento {asiento_id} no está disponible"
                        )
                    if asiento["precio_unitario"] is None:
                        raise LookupError(
                            f"El asiento {asiento_id} no tiene precio asignado"
                        )
                    asientos_por_id[asiento_id] = asiento
                    logger.info(
                        "Asiento disponible: asiento_id=%s evento_id=%s",
                        asiento_id,
                        evento_id,
                    )

                for asiento_id in asiento_ids:
                    actualizacion = session.execute(
                        text("""
                            UPDATE asientos
                            SET estado = 'vendido'
                            WHERE id = :asiento_id
                            AND evento_id = :evento_id
                            AND estado = 'disponible'
                        """),
                        {
                            "asiento_id": asiento_id,
                            "evento_id": evento_id,
                        },
                    )
                    if actualizacion.rowcount != 1:
                        raise LookupError(
                            f"El asiento {asiento_id} no está disponible"
                        )

                    precio = asientos_por_id[asiento_id]["precio_unitario"]
                    compra_id = session.execute(
                        text("""
                            INSERT INTO compras (
                                evento_id,
                                cliente_id,
                                tipo,
                                asiento_id,
                                zona_id,
                                operacion_id,
                                operation_id,
                                precio_unitario
                            )
                            VALUES (
                                :evento_id,
                                :cliente_id,
                                'numerada',
                                :asiento_id,
                                NULL,
                                :operacion_id,
                                :operation_id,
                                :precio_unitario
                            )
                            RETURNING id
                        """),
                        {
                            "evento_id": evento_id,
                            "cliente_id": cliente_id,
                            "asiento_id": asiento_id,
                            "operacion_id": operacion_id,
                            "operation_id": operation_id,
                            "precio_unitario": precio,
                        },
                    ).scalar_one()
                    compras.append({
                        "id": compra_id,
                        "evento_id": evento_id,
                        "tipo": "numerada",
                        "asiento_id": asiento_id,
                        "zona_id": None,
                        "operation_id": operation_id,
                        "precio_unitario": float(precio),
                    })

                total = sum(
                    (
                        asientos_por_id[asiento_id]["precio_unitario"]
                        for asiento_id in asiento_ids
                    ),
                    Decimal("0"),
                )
            else:
                zona = session.execute(
                    text("""
                        SELECT disponible, precio_unitario
                        FROM zonas
                        WHERE id = :zona_id
                        AND evento_id = :evento_id
                        FOR UPDATE
                    """),
                    {"zona_id": zona_id, "evento_id": evento_id},
                ).mappings().first()

                if zona is None:
                    raise LookupError("La zona no pertenece al evento")

                if zona["precio_unitario"] is None:
                    raise LookupError("La zona no tiene precio asignado")

                logger.info(
                    "Disponibilidad de zona: evento_id=%s zona_id=%s disponibles=%s solicitadas=%s",
                    evento_id,
                    zona_id,
                    zona["disponible"],
                    cantidad,
                )

                if zona["disponible"] < cantidad:
                    logger.warning(
                        "Compra rechazada: disponibilidad insuficiente en zona_id=%s",
                        zona_id,
                    )
                    raise LookupError("La zona no tiene disponibilidad suficiente")
                actualizacion = session.execute(
                    text("""
                        UPDATE zonas
                        SET disponible = disponible - :cantidad
                        WHERE id = :zona_id
                        AND evento_id = :evento_id
                        AND disponible >= :cantidad
                    """),
                    {
                        "zona_id": zona_id,
                        "evento_id": evento_id,
                        "cantidad": cantidad,
                    },
                )
                if actualizacion.rowcount != 1:
                    raise LookupError(
                        "La zona no tiene disponibilidad suficiente"
                    )

                precio = zona["precio_unitario"]
                for _ in range(cantidad):
                    compra_id = session.execute(
                        text("""
                            INSERT INTO compras (
                                evento_id,
                                cliente_id,
                                tipo,
                                asiento_id,
                                zona_id,
                                operacion_id,
                                operation_id,
                                precio_unitario
                            )
                            VALUES (
                                :evento_id,
                                :cliente_id,
                                'no_numerada',
                                NULL,
                                :zona_id,
                                :operacion_id,
                                :operation_id,
                                :precio_unitario
                            )
                            RETURNING id
                        """),
                        {
                            "evento_id": evento_id,
                            "cliente_id": cliente_id,
                            "zona_id": zona_id,
                            "operacion_id": operacion_id,
                            "operation_id": operation_id,
                            "precio_unitario": precio,
                        },
                    ).scalar_one()
                    compras.append({
                        "id": compra_id,
                        "evento_id": evento_id,
                        "tipo": "no_numerada",
                        "asiento_id": None,
                        "zona_id": zona_id,
                        "operation_id": operation_id,
                        "precio_unitario": float(precio),
                    })
                total = Decimal(str(precio)) * cantidad

            saldo_aplicado = Decimal("0.00")

            if usar_saldo:
                if aplicar_saldo is None:
                    raise ValueError("El servicio de saldo no esta disponible")

                saldo_aplicado = aplicar_saldo(
                    session,
                    cliente_id,
                    operacion_id,
                    total,
                )

            restante = total - saldo_aplicado

            if restante == 0:
                medio_pago = "saldo" if saldo_aplicado > 0 else "simulado"
            elif medio_pago == "saldo":
                raise ValueError("Saldo insuficiente para cubrir la compra")

            actualizacion_operacion = session.execute(
                text("""
                    UPDATE operaciones_compra
                    SET total = :total, saldo_aplicado = :saldo_aplicado, medio_pago = :medio_pago
                    WHERE id = :operacion_id
                """),
                {
                    "total": total,
                    "saldo_aplicado": saldo_aplicado,
                    "medio_pago": medio_pago,
                    "operacion_id": operacion_id,
                },
            )
            if actualizacion_operacion.rowcount != 1:
                raise RuntimeError(
                    "No se pudo completar el registro de la operación"
                )

            return "creada", _formatear_operacion(
                evento_id,
                operation_id,
                compras,
                total,
                idempotente=False,
                saldo_aplicado=saldo_aplicado,
                medio_pago=medio_pago,
            )
    except IntegrityError as error:
        raise ValueError(
            "No se pudo registrar la compra: existe un conflicto de integridad"
        ) from error


def _hash_payload_compra(evento_id, asiento_ids, zona_id, cantidad, usar_saldo=False, medio_pago="simulado"):
    payload = {
        "evento_id": evento_id,
        "asiento_ids": sorted(asiento_ids) if asiento_ids else None,
        "zona_id": zona_id,
        "cantidad": cantidad if zona_id is not None else None,
    }
    if usar_saldo:
        payload["usar_saldo"] = True
    if medio_pago != "simulado":
        payload["medio_pago"] = medio_pago
    return hashlib.sha256(
        json.dumps(
            payload,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()


def _formatear_operacion(
    evento_id,
    operation_id,
    compras,
    total,
    idempotente,
    saldo_aplicado=0,
    medio_pago=None,
):
    detalles = [dict(compra) for compra in compras]

    restante = (
        Decimal(str(total)) - Decimal(str(saldo_aplicado))
        if total is not None else None
    )

    datos_pago = {
        "saldo_aplicado": float(saldo_aplicado),
        "medio_pago": medio_pago,
        "importe_restante": float(restante) if restante is not None else None,
        "importe_pendiente": (
            float(restante)
            if medio_pago == "efectivo" and restante is not None
            else 0
        ),
        "estado_pago": (
            "pendiente_boleteria" if medio_pago == "efectivo"
            else "confirmado_simulado" if medio_pago
            else "no_registrado"
        ),
    }

    if len(detalles) == 1:
        detalles[0]["idempotente"] = idempotente
        detalles[0]["total"] = float(total) if total is not None else None
        detalles[0].update(datos_pago)
        return detalles[0]

    return {
        "evento_id": evento_id,
        "operation_id": operation_id,
        "compras": detalles,
        "total": float(total) if total is not None else None,
        "idempotente": idempotente,
        **datos_pago,
    }
