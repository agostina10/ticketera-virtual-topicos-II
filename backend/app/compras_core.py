from sqlalchemy import text
from sqlalchemy.exc import IntegrityError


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
    validar_evento=None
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
