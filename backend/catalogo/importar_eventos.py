import argparse
import os
import sys
from dataclasses import dataclass

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


SOURCE_DATABASE_ENV = "TICKETERA_SOURCE_DATABASE_URL"
TARGET_DATABASE_ENV = "CATALOGO_DATABASE_URL"
SOURCE_DATABASE_NAME = "ticketera_db"
TARGET_DATABASE_NAME = "ticketera_catalogo"

EVENT_COLUMNS = (
    "id",
    "nombre",
    "descripcion",
    "fecha",
    "lugar",
    "organizador_id",
    "estado",
)

SELECT_EVENTS = text("""
    SELECT id, nombre, descripcion, fecha, lugar, organizador_id, estado
    FROM eventos
    ORDER BY id
""")

INSERT_EVENT = text("""
    INSERT INTO eventos (
        id,
        nombre,
        descripcion,
        fecha,
        lugar,
        organizador_id,
        estado
    )
    VALUES (
        :id,
        :nombre,
        :descripcion,
        :fecha,
        :lugar,
        :organizador_id,
        :estado
    )
""")


class ImportacionError(Exception):
    pass


@dataclass(frozen=True)
class PlanImportacion:
    cantidad_origen: int
    cantidad_destino: int
    identicos: int
    eventos_a_insertar: tuple


@dataclass(frozen=True)
class ResultadoImportacion:
    plan: PlanImportacion
    cantidad_final: int
    proximo_id: int | None


def _obtener_url(variable, nombre_base):
    valor = os.environ.get(variable)

    if not valor:
        raise ImportacionError(
            f"Falta configurar la variable {variable}."
        )

    try:
        url = make_url(valor)
    except ArgumentError:
        raise ImportacionError(
            f"{variable} no contiene una URL válida."
        ) from None

    if url.get_backend_name() != "postgresql":
        raise ImportacionError(
            f"{variable} debe apuntar a PostgreSQL."
        )

    if url.database != nombre_base:
        raise ImportacionError(
            f"{variable} debe apuntar a la base {nombre_base}."
        )

    if url.drivername == "postgresql":
        url = url.set(drivername="postgresql+psycopg")

    return url


def _validar_eventos(eventos, origen):
    for evento in eventos:
        evento_id = evento["id"]
        organizador_id = evento["organizador_id"]

        if (
            isinstance(evento_id, bool)
            or not isinstance(evento_id, int)
            or evento_id <= 0
        ):
            raise ImportacionError(
                f"ID de evento inválido en {origen}: {evento_id!r}."
            )

        if (
            isinstance(organizador_id, bool)
            or not isinstance(organizador_id, int)
            or organizador_id <= 0
        ):
            raise ImportacionError(
                f"organizador_id inválido para el evento {evento_id} "
                f"en {origen}."
            )

        for campo in ("nombre", "fecha", "lugar", "estado"):
            if not isinstance(evento[campo], str) or not evento[campo]:
                raise ImportacionError(
                    f"Campo {campo} inválido para el evento {evento_id} "
                    f"en {origen}."
                )

        descripcion = evento["descripcion"]
        if descripcion is not None and not isinstance(descripcion, str):
            raise ImportacionError(
                f"Campo descripcion inválido para el evento {evento_id} "
                f"en {origen}."
            )


def _leer_eventos(connection, origen):
    cantidad = connection.execute(
        text("SELECT COUNT(*) FROM eventos")
    ).scalar_one()

    eventos = [
        dict(fila)
        for fila in connection.execute(SELECT_EVENTS).mappings().all()
    ]

    if cantidad != len(eventos):
        raise ImportacionError(
            f"El conteo de eventos de {origen} no coincide con las filas leídas."
        )

    _validar_eventos(eventos, origen)
    return cantidad, eventos


def _leer_eventos_origen(engine):
    with engine.connect() as connection:
        with connection.begin():
            connection.exec_driver_sql(
                "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
            )

            evento_sin_organizador = connection.execute(text("""
                SELECT e.id
                FROM eventos AS e
                LEFT JOIN usuarios AS u ON u.id = e.organizador_id
                WHERE u.id IS NULL
                ORDER BY e.id
                LIMIT 1
            """)).scalar_one_or_none()

            if evento_sin_organizador is not None:
                raise ImportacionError(
                    "El evento "
                    f"{evento_sin_organizador} referencia un organizador "
                    "inexistente en el origen."
                )

            _, eventos = _leer_eventos(connection, "el origen")
            return eventos


def _indexar_eventos(eventos, origen):
    indexados = {}

    for evento in eventos:
        evento_id = evento["id"]
        if evento_id in indexados:
            raise ImportacionError(
                f"ID de evento duplicado en {origen}: {evento_id}."
            )
        indexados[evento_id] = evento

    return indexados


def _valores_evento(evento):
    return tuple(evento[campo] for campo in EVENT_COLUMNS)


def planificar_importacion(eventos_origen, eventos_destino):
    origen = _indexar_eventos(eventos_origen, "el origen")
    destino = _indexar_eventos(eventos_destino, "el destino")

    conflictos = []
    extras = []
    identicos = 0

    for evento_id, evento_destino in destino.items():
        evento_origen = origen.get(evento_id)

        if evento_origen is None:
            extras.append(evento_id)
        elif _valores_evento(evento_origen) != _valores_evento(evento_destino):
            conflictos.append(evento_id)
        else:
            identicos += 1

    if conflictos or extras:
        detalles = []
        if conflictos:
            detalles.append(
                "IDs con datos distintos: "
                + ", ".join(str(evento_id) for evento_id in sorted(conflictos)[:10])
            )
        if extras:
            detalles.append(
                "IDs presentes solo en destino: "
                + ", ".join(str(evento_id) for evento_id in sorted(extras)[:10])
            )
        raise ImportacionError(
            "El destino contiene conflictos; no se sobrescribirán ni borrarán "
            "filas. " + "; ".join(detalles)
        )

    eventos_a_insertar = tuple(
        evento
        for evento_id, evento in origen.items()
        if evento_id not in destino
    )

    return PlanImportacion(
        cantidad_origen=len(origen),
        cantidad_destino=len(destino),
        identicos=identicos,
        eventos_a_insertar=eventos_a_insertar,
    )


def _ajustar_secuencia(connection):
    nombre_secuencia = connection.execute(text("""
        SELECT pg_get_serial_sequence('eventos', 'id')
    """)).scalar_one_or_none()

    if not nombre_secuencia:
        raise ImportacionError(
            "No se encontró la secuencia PostgreSQL de eventos.id."
        )

    partes_secuencia = connection.execute(
        text("""
            SELECT n.nspname, c.relname
            FROM pg_class AS c
            JOIN pg_namespace AS n ON n.oid = c.relnamespace
            WHERE c.oid = CAST(:nombre_secuencia AS regclass)
            AND c.relkind = 'S'
        """),
        {"nombre_secuencia": nombre_secuencia}
    ).one_or_none()

    if partes_secuencia is None:
        raise ImportacionError(
            "No se pudo resolver la secuencia PostgreSQL de eventos.id."
        )

    esquema, secuencia = partes_secuencia
    preparador = connection.dialect.identifier_preparer
    secuencia_quoted = ".".join((
        preparador.quote_identifier(esquema),
        preparador.quote_identifier(secuencia),
    ))

    ultimo_valor, fue_llamada = connection.exec_driver_sql(
        f"SELECT last_value, is_called FROM {secuencia_quoted}"
    ).one()
    max_id = connection.execute(
        text("SELECT MAX(id) FROM eventos")
    ).scalar_one()

    if max_id is None:
        valor_secuencia = ultimo_valor
        secuencia_llamada = fue_llamada
    else:
        valor_secuencia = max(ultimo_valor, max_id)
        secuencia_llamada = True

    connection.execute(
        text("""
            SELECT setval(
                CAST(:nombre_secuencia AS regclass),
                :valor_secuencia,
                :secuencia_llamada
            )
        """),
        {
            "nombre_secuencia": nombre_secuencia,
            "valor_secuencia": valor_secuencia,
            "secuencia_llamada": secuencia_llamada,
        }
    )

    return (
        valor_secuencia + 1
        if secuencia_llamada
        else valor_secuencia
    )


def importar_eventos(engine_origen, engine_destino, dry_run):
    eventos_origen = _leer_eventos_origen(engine_origen)

    with engine_destino.connect() as connection:
        with connection.begin():
            if dry_run:
                connection.exec_driver_sql(
                    "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
                )
            else:
                connection.exec_driver_sql(
                    "SET TRANSACTION ISOLATION LEVEL SERIALIZABLE"
                )
                connection.exec_driver_sql(
                    "LOCK TABLE eventos IN SHARE ROW EXCLUSIVE MODE"
                )

            cantidad_destino, eventos_destino = _leer_eventos(
                connection,
                "el destino"
            )

            if cantidad_destino != len(eventos_destino):
                raise ImportacionError(
                    "El conteo de eventos del destino no coincide con las filas leídas."
                )

            plan = planificar_importacion(
                eventos_origen,
                eventos_destino
            )

            if dry_run:
                return ResultadoImportacion(
                    plan=plan,
                    cantidad_final=cantidad_destino,
                    proximo_id=None,
                )

            if plan.eventos_a_insertar:
                connection.execute(
                    INSERT_EVENT,
                    list(plan.eventos_a_insertar)
                )

            cantidad_final, eventos_finales = _leer_eventos(
                connection,
                "el destino después de importar"
            )

            if cantidad_final != plan.cantidad_origen:
                raise ImportacionError(
                    "El conteo final del destino no coincide con el origen."
                )

            verificacion = planificar_importacion(
                eventos_origen,
                eventos_finales
            )

            if verificacion.identicos != plan.cantidad_origen:
                raise ImportacionError(
                    "La verificación final de los eventos no coincide con el origen."
                )

            eventos_origen_actuales = _leer_eventos_origen(engine_origen)
            if eventos_origen_actuales != eventos_origen:
                raise ImportacionError(
                    "La fuente cambió durante la importación. "
                    "Se requiere congelar sus escrituras y volver a ejecutar."
                )

            proximo_id = _ajustar_secuencia(connection)

            return ResultadoImportacion(
                plan=plan,
                cantidad_final=cantidad_final,
                proximo_id=proximo_id,
            )


def _crear_parser():
    parser = argparse.ArgumentParser(
        description=(
            "Importa eventos desde ticketera_db hacia ticketera_catalogo."
        )
    )
    modo = parser.add_mutually_exclusive_group(required=True)
    modo.add_argument(
        "--dry-run",
        action="store_true",
        help="valida y muestra el plan sin escribir ni ajustar la secuencia",
    )
    modo.add_argument(
        "--apply",
        action="store_true",
        help="aplica la importación; requiere congelar escrituras en el origen",
    )
    return parser


def main(argv=None):
    args = _crear_parser().parse_args(argv)

    try:
        url_origen = _obtener_url(
            SOURCE_DATABASE_ENV,
            SOURCE_DATABASE_NAME
        )
        url_destino = _obtener_url(
            TARGET_DATABASE_ENV,
            TARGET_DATABASE_NAME
        )
    except ImportacionError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    engines = []
    try:
        engine_origen = create_engine(url_origen, pool_pre_ping=True)
        engines.append(engine_origen)
        engine_destino = create_engine(url_destino, pool_pre_ping=True)
        engines.append(engine_destino)

        resultado = importar_eventos(
            engine_origen,
            engine_destino,
            dry_run=args.dry_run
        )
    except ImportacionError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    finally:
        for engine in engines:
            engine.dispose()

    modo = "DRY-RUN" if args.dry_run else "APLICADA"
    print(f"Modo: {modo}")
    print(f"Origen: {SOURCE_DATABASE_NAME}")
    print(f"Destino: {TARGET_DATABASE_NAME}")
    print(f"Eventos en origen: {resultado.plan.cantidad_origen}")
    print(f"Eventos existentes e idénticos: {resultado.plan.identicos}")
    print(f"Eventos a insertar: {len(resultado.plan.eventos_a_insertar)}")
    print(f"Eventos en destino antes: {resultado.plan.cantidad_destino}")

    if args.dry_run:
        print(
            "Eventos en destino tras aplicar (esperado): "
            f"{resultado.plan.cantidad_origen}"
        )
        print("No se escribieron datos ni se modificó la secuencia.")
    else:
        print(f"Eventos en destino después: {resultado.cantidad_final}")
        print(f"Próximo ID de evento: {resultado.proximo_id}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
