import argparse
import os
import sys
from dataclasses import dataclass

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


SOURCE_DATABASE_ENV = "TICKETERA_SOURCE_DATABASE_URL"
TARGET_DATABASE_ENV = "VENTAS_DATABASE_URL"
SOURCE_DATABASE_NAME = "ticketera_db"
TARGET_DATABASE_NAME = "ticketera_ventas"

ASIENTO_COLUMNS = ("id", "evento_id", "nombre", "estado")
ZONA_COLUMNS = (
    "id",
    "evento_id",
    "nombre",
    "disponibilidad_total",
    "disponible",
)
COMPRA_COLUMNS = (
    "id",
    "evento_id",
    "cliente_id",
    "tipo",
    "asiento_id",
    "zona_id",
    "operation_id",
)
TABLAS = ("asientos", "zonas", "compras")

INSERT_ASIENTO = text("""
    INSERT INTO asientos (id, evento_id, nombre, estado)
    VALUES (:id, :evento_id, :nombre, :estado)
""")
INSERT_ZONA = text("""
    INSERT INTO zonas (
        id,
        evento_id,
        nombre,
        disponibilidad_total,
        disponible
    )
    VALUES (
        :id,
        :evento_id,
        :nombre,
        :disponibilidad_total,
        :disponible
    )
""")
INSERT_COMPRA = text("""
    INSERT INTO compras (
        id,
        evento_id,
        cliente_id,
        tipo,
        asiento_id,
        zona_id,
        operation_id
    )
    VALUES (
        :id,
        :evento_id,
        :cliente_id,
        :tipo,
        :asiento_id,
        :zona_id,
        :operation_id
    )
""")


class ImportacionError(Exception):
    pass


@dataclass(frozen=True)
class DatosVentas:
    asientos: tuple
    zonas: tuple
    compras: tuple
    evento_ids: frozenset
    usuario_ids: frozenset


@dataclass(frozen=True)
class PlanImportacion:
    cantidad_asientos_origen: int
    cantidad_zonas_origen: int
    cantidad_compras_origen: int
    cantidad_asientos_destino: int
    cantidad_zonas_destino: int
    cantidad_compras_destino: int
    asientos_identicos: int
    zonas_identicas: int
    compras_identicas: int
    asientos_a_insertar: tuple
    zonas_a_insertar: tuple
    compras_a_insertar: tuple


@dataclass(frozen=True)
class ResultadoImportacion:
    plan: PlanImportacion
    cantidades_finales: tuple
    proximos_ids: tuple | None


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


def _es_entero_positivo(valor):
    return (
        isinstance(valor, int)
        and not isinstance(valor, bool)
        and valor > 0
    )


def _validar_ids(ids, nombre, origen):
    vistos = set()

    for valor in ids:
        if not _es_entero_positivo(valor):
            raise ImportacionError(
                f"ID inválido en {nombre} de {origen}: {valor!r}."
            )
        if valor in vistos:
            raise ImportacionError(
                f"ID duplicado en {nombre} de {origen}: {valor}."
            )
        vistos.add(valor)

    return vistos


def _indexar(filas, tabla, origen):
    indexados = {}

    for fila in filas:
        fila_id = fila["id"]
        if not _es_entero_positivo(fila_id):
            raise ImportacionError(
                f"ID inválido en {tabla} de {origen}: {fila_id!r}."
            )
        if fila_id in indexados:
            raise ImportacionError(
                f"ID duplicado en {tabla} de {origen}: {fila_id}."
            )
        indexados[fila_id] = fila

    return indexados


def _validar_datos(datos, origen):
    evento_ids = _validar_ids(datos.evento_ids, "eventos", origen)
    usuario_ids = _validar_ids(datos.usuario_ids, "usuarios", origen)
    asientos = _indexar(datos.asientos, "asientos", origen)
    zonas = _indexar(datos.zonas, "zonas", origen)
    _indexar(datos.compras, "compras", origen)

    nombres_asientos = set()
    for asiento in datos.asientos:
        asiento_id = asiento["id"]
        evento_id = asiento["evento_id"]

        if not _es_entero_positivo(asiento_id):
            raise ImportacionError(
                f"ID de asiento inválido en {origen}: {asiento_id!r}."
            )
        if not _es_entero_positivo(evento_id) or evento_id not in evento_ids:
            raise ImportacionError(
                f"El asiento {asiento_id} referencia el evento "
                f"inexistente {evento_id} en {origen}."
            )
        if not isinstance(asiento["nombre"], str) or not asiento["nombre"].strip():
            raise ImportacionError(
                f"Nombre inválido para el asiento {asiento_id} en {origen}."
            )
        if asiento["estado"] not in ("disponible", "vendido"):
            raise ImportacionError(
                f"Estado inválido para el asiento {asiento_id} en {origen}."
            )

        clave = (evento_id, asiento["nombre"])
        if clave in nombres_asientos:
            raise ImportacionError(
                f"Asiento duplicado por evento y nombre en {origen}: {clave!r}."
            )
        nombres_asientos.add(clave)

    nombres_zonas = set()
    for zona in datos.zonas:
        zona_id = zona["id"]
        evento_id = zona["evento_id"]
        total = zona["disponibilidad_total"]
        disponible = zona["disponible"]

        if not _es_entero_positivo(zona_id):
            raise ImportacionError(
                f"ID de zona inválido en {origen}: {zona_id!r}."
            )
        if not _es_entero_positivo(evento_id) or evento_id not in evento_ids:
            raise ImportacionError(
                f"La zona {zona_id} referencia el evento "
                f"inexistente {evento_id} en {origen}."
            )
        if not isinstance(zona["nombre"], str) or not zona["nombre"].strip():
            raise ImportacionError(
                f"Nombre inválido para la zona {zona_id} en {origen}."
            )
        if (
            not isinstance(total, int)
            or isinstance(total, bool)
            or total < 0
            or not isinstance(disponible, int)
            or isinstance(disponible, bool)
            or disponible < 0
            or disponible > total
        ):
            raise ImportacionError(
                f"Disponibilidad inválida para la zona {zona_id} en {origen}."
            )

        clave = (evento_id, zona["nombre"])
        if clave in nombres_zonas:
            raise ImportacionError(
                f"Zona duplicada por evento y nombre en {origen}: {clave!r}."
            )
        nombres_zonas.add(clave)

    operaciones = set()
    asientos_vendidos = set()
    ventas_por_zona = {}
    for compra in datos.compras:
        compra_id = compra["id"]
        evento_id = compra["evento_id"]
        cliente_id = compra["cliente_id"]
        asiento_id = compra["asiento_id"]
        zona_id = compra["zona_id"]
        operation_id = compra["operation_id"]

        if not _es_entero_positivo(compra_id):
            raise ImportacionError(
                f"ID de compra inválido en {origen}: {compra_id!r}."
            )
        if not _es_entero_positivo(evento_id) or evento_id not in evento_ids:
            raise ImportacionError(
                f"La compra {compra_id} referencia el evento "
                f"inexistente {evento_id} en {origen}."
            )
        if not _es_entero_positivo(cliente_id) or cliente_id not in usuario_ids:
            raise ImportacionError(
                f"La compra {compra_id} referencia el cliente "
                f"inexistente o inválido {cliente_id!r} en {origen}."
            )
        if not isinstance(operation_id, str) or not operation_id:
            raise ImportacionError(
                f"operation_id inválido para la compra {compra_id} en {origen}."
            )

        clave_operacion = (cliente_id, operation_id)
        if clave_operacion in operaciones:
            raise ImportacionError(
                f"operation_id duplicado en {origen}: {clave_operacion!r}."
            )
        operaciones.add(clave_operacion)

        if compra["tipo"] == "numerada":
            asiento = asientos.get(asiento_id)
            if (
                not _es_entero_positivo(asiento_id)
                or zona_id is not None
                or asiento is None
                or asiento["evento_id"] != evento_id
            ):
                raise ImportacionError(
                    f"Referencia de asiento inválida para la compra "
                    f"{compra_id} en {origen}."
                )
            if asiento_id in asientos_vendidos:
                raise ImportacionError(
                    f"El asiento {asiento_id} tiene más de una compra en {origen}."
                )
            asientos_vendidos.add(asiento_id)
        elif compra["tipo"] == "no_numerada":
            zona = zonas.get(zona_id)
            if (
                not _es_entero_positivo(zona_id)
                or asiento_id is not None
                or zona is None
                or zona["evento_id"] != evento_id
            ):
                raise ImportacionError(
                    f"Referencia de zona inválida para la compra "
                    f"{compra_id} en {origen}."
                )
            ventas_por_zona[zona_id] = ventas_por_zona.get(zona_id, 0) + 1
        else:
            raise ImportacionError(
                f"Tipo de compra inválido para la compra {compra_id} en {origen}."
            )

    for asiento_id, asiento in asientos.items():
        esta_vendido = asiento_id in asientos_vendidos
        if (asiento["estado"] == "vendido") != esta_vendido:
            raise ImportacionError(
                f"El estado del asiento {asiento_id} no coincide con sus "
                f"compras en {origen}."
            )

    for zona_id, zona in zonas.items():
        esperado = zona["disponibilidad_total"] - ventas_por_zona.get(zona_id, 0)
        if zona["disponible"] != esperado:
            raise ImportacionError(
                f"La disponibilidad de la zona {zona_id} no coincide con sus "
                f"compras en {origen}."
            )


def _leer_ids(connection, tabla, origen):
    ids = connection.execute(
        text(f"SELECT id FROM {tabla} ORDER BY id")
    ).scalars().all()
    _validar_ids(ids, tabla, origen)
    return frozenset(ids)


def _leer_tabla(connection, tabla, columnas, origen):
    cantidad = connection.execute(
        text(f"SELECT COUNT(*) FROM {tabla}")
    ).scalar_one()
    filas = tuple(
        dict(fila)
        for fila in connection.execute(
            text(
                f"SELECT {', '.join(columnas)} "
                f"FROM {tabla} ORDER BY id"
            )
        ).mappings().all()
    )

    if cantidad != len(filas):
        raise ImportacionError(
            f"El conteo de {tabla} de {origen} no coincide con las filas leídas."
        )

    return filas


def _leer_datos_ventas(connection, origen, evento_ids, usuario_ids):
    datos = DatosVentas(
        asientos=_leer_tabla(
            connection,
            "asientos",
            ASIENTO_COLUMNS,
            origen,
        ),
        zonas=_leer_tabla(
            connection,
            "zonas",
            ZONA_COLUMNS,
            origen,
        ),
        compras=_leer_tabla(
            connection,
            "compras",
            COMPRA_COLUMNS,
            origen,
        ),
        evento_ids=evento_ids,
        usuario_ids=usuario_ids,
    )
    _validar_datos(datos, origen)
    return datos


def _leer_datos_origen(engine):
    with engine.connect() as connection:
        with connection.begin():
            connection.exec_driver_sql(
                "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
            )
            evento_ids = _leer_ids(connection, "eventos", "el origen")
            usuario_ids = _leer_ids(connection, "usuarios", "el origen")
            return _leer_datos_ventas(
                connection,
                "el origen",
                evento_ids,
                usuario_ids,
            )


def _valores(fila, columnas):
    return tuple(fila[columna] for columna in columnas)


def _planificar_tabla(filas_origen, filas_destino, columnas, tabla):
    origen = _indexar(filas_origen, tabla, "el origen")
    destino = _indexar(filas_destino, tabla, "el destino")
    conflictos = []
    extras = []
    identicos = 0

    for fila_id, fila_destino in destino.items():
        fila_origen = origen.get(fila_id)
        if fila_origen is None:
            extras.append(fila_id)
        elif _valores(fila_origen, columnas) != _valores(fila_destino, columnas):
            conflictos.append(fila_id)
        else:
            identicos += 1

    if conflictos or extras:
        detalles = []
        if conflictos:
            detalles.append(
                "IDs con datos distintos: "
                + ", ".join(str(fila_id) for fila_id in sorted(conflictos)[:10])
            )
        if extras:
            detalles.append(
                "IDs presentes solo en destino: "
                + ", ".join(str(fila_id) for fila_id in sorted(extras)[:10])
            )
        raise ImportacionError(
            f"Conflictos en {tabla}; no se sobrescribirán ni borrarán filas. "
            + "; ".join(detalles)
        )

    faltantes = tuple(
        fila
        for fila_id, fila in origen.items()
        if fila_id not in destino
    )
    return identicos, faltantes


def planificar_importacion(datos_origen, datos_destino):
    _validar_datos(datos_origen, "el origen")
    _validar_datos(datos_destino, "el destino")

    asientos_identicos, asientos_a_insertar = _planificar_tabla(
        datos_origen.asientos,
        datos_destino.asientos,
        ASIENTO_COLUMNS,
        "asientos",
    )
    zonas_identicas, zonas_a_insertar = _planificar_tabla(
        datos_origen.zonas,
        datos_destino.zonas,
        ZONA_COLUMNS,
        "zonas",
    )
    compras_identicas, compras_a_insertar = _planificar_tabla(
        datos_origen.compras,
        datos_destino.compras,
        COMPRA_COLUMNS,
        "compras",
    )

    return PlanImportacion(
        cantidad_asientos_origen=len(datos_origen.asientos),
        cantidad_zonas_origen=len(datos_origen.zonas),
        cantidad_compras_origen=len(datos_origen.compras),
        cantidad_asientos_destino=len(datos_destino.asientos),
        cantidad_zonas_destino=len(datos_destino.zonas),
        cantidad_compras_destino=len(datos_destino.compras),
        asientos_identicos=asientos_identicos,
        zonas_identicas=zonas_identicas,
        compras_identicas=compras_identicas,
        asientos_a_insertar=asientos_a_insertar,
        zonas_a_insertar=zonas_a_insertar,
        compras_a_insertar=compras_a_insertar,
    )


def _ajustar_secuencia(connection, tabla):
    nombre_secuencia = connection.execute(
        text("""
            SELECT pg_get_serial_sequence(:tabla, 'id')
        """),
        {"tabla": tabla},
    ).scalar_one_or_none()

    if not nombre_secuencia:
        raise ImportacionError(
            f"No se encontró la secuencia PostgreSQL de {tabla}.id."
        )

    partes_secuencia = connection.execute(
        text("""
            SELECT n.nspname, c.relname
            FROM pg_class AS c
            JOIN pg_namespace AS n ON n.oid = c.relnamespace
            WHERE c.oid = CAST(:nombre_secuencia AS regclass)
            AND c.relkind = 'S'
        """),
        {"nombre_secuencia": nombre_secuencia},
    ).one_or_none()

    if partes_secuencia is None:
        raise ImportacionError(
            f"No se pudo resolver la secuencia PostgreSQL de {tabla}.id."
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
        text(f"SELECT MAX(id) FROM {tabla}")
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
        },
    )

    return (
        valor_secuencia + 1
        if secuencia_llamada
        else valor_secuencia
    )


def _cantidades(datos):
    return (
        len(datos.asientos),
        len(datos.zonas),
        len(datos.compras),
    )


def importar_ventas(engine_origen, engine_destino, dry_run):
    datos_origen = _leer_datos_origen(engine_origen)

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
                    "LOCK TABLE asientos, zonas, compras "
                    "IN SHARE ROW EXCLUSIVE MODE"
                )

            datos_destino = _leer_datos_ventas(
                connection,
                "el destino",
                datos_origen.evento_ids,
                datos_origen.usuario_ids,
            )
            plan = planificar_importacion(datos_origen, datos_destino)

            if dry_run:
                return ResultadoImportacion(
                    plan=plan,
                    cantidades_finales=_cantidades(datos_origen),
                    proximos_ids=None,
                )

            if plan.asientos_a_insertar:
                connection.execute(
                    INSERT_ASIENTO,
                    list(plan.asientos_a_insertar),
                )
            if plan.zonas_a_insertar:
                connection.execute(
                    INSERT_ZONA,
                    list(plan.zonas_a_insertar),
                )
            if plan.compras_a_insertar:
                connection.execute(
                    INSERT_COMPRA,
                    list(plan.compras_a_insertar),
                )

            datos_finales = _leer_datos_ventas(
                connection,
                "el destino después de importar",
                datos_origen.evento_ids,
                datos_origen.usuario_ids,
            )
            plan_final = planificar_importacion(datos_origen, datos_finales)
            if (
                plan_final.asientos_identicos != plan_final.cantidad_asientos_origen
                or plan_final.zonas_identicas != plan_final.cantidad_zonas_origen
                or plan_final.compras_identicas != plan_final.cantidad_compras_origen
            ):
                raise ImportacionError(
                    "La verificación final no coincide con los datos de origen."
                )

            if _leer_datos_origen(engine_origen) != datos_origen:
                raise ImportacionError(
                    "La fuente cambió durante la importación. "
                    "Se requiere congelar sus escrituras y volver a ejecutar."
                )

            proximos_ids = tuple(
                _ajustar_secuencia(connection, tabla)
                for tabla in TABLAS
            )

            return ResultadoImportacion(
                plan=plan,
                cantidades_finales=_cantidades(datos_finales),
                proximos_ids=proximos_ids,
            )


def _crear_parser():
    parser = argparse.ArgumentParser(
        description=(
            "Importa inventario y compras desde ticketera_db hacia "
            "ticketera_ventas."
        )
    )
    modo = parser.add_mutually_exclusive_group(required=True)
    modo.add_argument(
        "--dry-run",
        action="store_true",
        help="valida y muestra el plan en transacciones de solo lectura",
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
            SOURCE_DATABASE_NAME,
        )
        url_destino = _obtener_url(
            TARGET_DATABASE_ENV,
            TARGET_DATABASE_NAME,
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

        resultado = importar_ventas(
            engine_origen,
            engine_destino,
            dry_run=args.dry_run,
        )
    except ImportacionError as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    finally:
        for engine in engines:
            engine.dispose()

    print(f"Modo: {'DRY-RUN' if args.dry_run else 'APLICADA'}")
    print(f"Origen: {SOURCE_DATABASE_NAME}")
    print(f"Destino: {TARGET_DATABASE_NAME}")
    print(
        "Filas en origen (asientos/zonas/compras): "
        f"{resultado.plan.cantidad_asientos_origen}/"
        f"{resultado.plan.cantidad_zonas_origen}/"
        f"{resultado.plan.cantidad_compras_origen}"
    )
    print(
        "Filas existentes e idénticas: "
        f"{resultado.plan.asientos_identicos}/"
        f"{resultado.plan.zonas_identicas}/"
        f"{resultado.plan.compras_identicas}"
    )
    print(
        "Filas a insertar: "
        f"{len(resultado.plan.asientos_a_insertar)}/"
        f"{len(resultado.plan.zonas_a_insertar)}/"
        f"{len(resultado.plan.compras_a_insertar)}"
    )
    print(
        "Filas en destino antes: "
        f"{resultado.plan.cantidad_asientos_destino}/"
        f"{resultado.plan.cantidad_zonas_destino}/"
        f"{resultado.plan.cantidad_compras_destino}"
    )

    if args.dry_run:
        print(
            "Filas esperadas en destino después: "
            f"{resultado.cantidades_finales[0]}/"
            f"{resultado.cantidades_finales[1]}/"
            f"{resultado.cantidades_finales[2]}"
        )
        print("No se escribieron datos ni se modificaron secuencias.")
    else:
        print(
            "Filas en destino después: "
            f"{resultado.cantidades_finales[0]}/"
            f"{resultado.cantidades_finales[1]}/"
            f"{resultado.cantidades_finales[2]}"
        )
        print(
            "Próximos IDs (asientos/zonas/compras): "
            f"{resultado.proximos_ids[0]}/"
            f"{resultado.proximos_ids[1]}/"
            f"{resultado.proximos_ids[2]}"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
