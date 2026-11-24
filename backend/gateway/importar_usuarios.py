import argparse
import os
import sys
from dataclasses import dataclass

from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError

from app.usuarios import RolUsuario


SOURCE_DATABASE_ENV = "TICKETERA_SOURCE_DATABASE_URL"
TARGET_DATABASE_ENV = "GATEWAY_DATABASE_URL"
SOURCE_DATABASE_NAME = "ticketera_db"
TARGET_DATABASE_NAME = "ticketera_gateway"
USER_COLUMNS = ("id", "nombre", "email", "rol", "contrasena_hash")
VALID_ROLES = frozenset(rol.value for rol in RolUsuario)

INSERT_USER = text("""
    INSERT INTO usuarios (id, nombre, email, rol, contrasena_hash)
    VALUES (:id, :nombre, :email, :rol, :contrasena_hash)
""")


class ImportacionError(Exception):
    pass


@dataclass(frozen=True)
class PlanImportacion:
    cantidad_origen: int
    cantidad_destino: int
    identicos: int
    usuarios_a_insertar: tuple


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


def _validar_id(valor, origen):
    if (
        isinstance(valor, bool)
        or not isinstance(valor, int)
        or valor <= 0
    ):
        raise ImportacionError(
            f"ID de usuario inválido en {origen}: {valor!r}."
        )


def _validar_usuarios(usuarios, origen):
    ids = set()
    emails = set()

    for usuario in usuarios:
        usuario_id = usuario["id"]
        nombre = usuario["nombre"]
        email = usuario["email"]
        rol = usuario["rol"]
        contrasena_hash = usuario["contrasena_hash"]

        _validar_id(usuario_id, origen)

        if usuario_id in ids:
            raise ImportacionError(
                f"ID de usuario duplicado en {origen}: {usuario_id}."
            )
        ids.add(usuario_id)

        if not isinstance(nombre, str) or not nombre.strip():
            raise ImportacionError(
                f"Nombre inválido para el usuario {usuario_id} en {origen}."
            )
        if not isinstance(email, str) or not email.strip():
            raise ImportacionError(
                f"Email inválido para el usuario {usuario_id} en {origen}."
            )
        if email in emails:
            raise ImportacionError(
                f"Email duplicado en {origen}: {email}."
            )
        emails.add(email)

        if not isinstance(rol, str) or rol not in VALID_ROLES:
            raise ImportacionError(
                f"Rol inválido para el usuario {usuario_id} en {origen}."
            )
        if contrasena_hash is not None and not isinstance(
            contrasena_hash,
            str,
        ):
            raise ImportacionError(
                f"Hash de contraseña inválido para el usuario "
                f"{usuario_id} en {origen}."
            )


def _leer_usuarios(connection, origen):
    cantidad = connection.execute(
        text("SELECT COUNT(*) FROM usuarios")
    ).scalar_one()
    usuarios = tuple(
        dict(fila)
        for fila in connection.execute(
            text("""
                SELECT id, nombre, email, rol, contrasena_hash
                FROM usuarios
                ORDER BY id
            """)
        ).mappings().all()
    )

    if cantidad != len(usuarios):
        raise ImportacionError(
            f"El conteo de usuarios de {origen} no coincide con las filas leídas."
        )

    _validar_usuarios(usuarios, origen)
    return usuarios


def _leer_usuarios_origen(engine):
    with engine.connect() as connection:
        with connection.begin():
            connection.exec_driver_sql(
                "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY"
            )
            return _leer_usuarios(connection, "el origen")


def _indexar_usuarios(usuarios, origen):
    indexados = {}

    for usuario in usuarios:
        usuario_id = usuario["id"]
        if usuario_id in indexados:
            raise ImportacionError(
                f"ID de usuario duplicado en {origen}: {usuario_id}."
            )
        indexados[usuario_id] = usuario

    return indexados


def planificar_importacion(usuarios_origen, usuarios_destino):
    _validar_usuarios(usuarios_origen, "el origen")
    _validar_usuarios(usuarios_destino, "el destino")
    origen = _indexar_usuarios(usuarios_origen, "el origen")
    destino = _indexar_usuarios(usuarios_destino, "el destino")
    ids_por_email = {
        usuario["email"]: usuario["id"]
        for usuario in usuarios_origen
    }

    conflictos_email = sorted(
        (ids_por_email[usuario["email"]], usuario["id"])
        for usuario in usuarios_destino
        if usuario["email"] in ids_por_email
        and ids_por_email[usuario["email"]] != usuario["id"]
    )
    conflictos_id = []
    extras = []
    identicos = 0

    for usuario_id, usuario_destino in destino.items():
        usuario_origen = origen.get(usuario_id)

        if usuario_origen is None:
            extras.append(usuario_id)
        elif tuple(usuario_origen[campo] for campo in USER_COLUMNS) != tuple(
            usuario_destino[campo] for campo in USER_COLUMNS
        ):
            conflictos_id.append(usuario_id)
        else:
            identicos += 1

    if conflictos_email or conflictos_id or extras:
        detalles = []
        if conflictos_email:
            detalles.append(
                "emails asociados a IDs distintos (origen/destino): "
                + ", ".join(
                    f"{origen_id}/{destino_id}"
                    for origen_id, destino_id in conflictos_email[:10]
                )
            )
        if conflictos_id:
            detalles.append(
                "IDs con datos distintos: "
                + ", ".join(str(usuario_id) for usuario_id in sorted(conflictos_id)[:10])
            )
        if extras:
            detalles.append(
                "IDs presentes solo en destino: "
                + ", ".join(str(usuario_id) for usuario_id in sorted(extras)[:10])
            )
        raise ImportacionError(
            "El destino contiene conflictos; no se sobrescribirán ni borrarán "
            "usuarios. " + "; ".join(detalles)
        )

    usuarios_a_insertar = tuple(
        usuario
        for usuario_id, usuario in origen.items()
        if usuario_id not in destino
    )

    return PlanImportacion(
        cantidad_origen=len(origen),
        cantidad_destino=len(destino),
        identicos=identicos,
        usuarios_a_insertar=usuarios_a_insertar,
    )


def _ajustar_secuencia(connection):
    nombre_secuencia = connection.execute(text("""
        SELECT pg_get_serial_sequence('usuarios', 'id')
    """)).scalar_one_or_none()

    if not nombre_secuencia:
        raise ImportacionError(
            "No se encontró la secuencia PostgreSQL de usuarios.id."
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
            "No se pudo resolver la secuencia PostgreSQL de usuarios.id."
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
        text("SELECT MAX(id) FROM usuarios")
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


def importar_usuarios(engine_origen, engine_destino, dry_run):
    usuarios_origen = _leer_usuarios_origen(engine_origen)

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
                    "LOCK TABLE usuarios IN SHARE ROW EXCLUSIVE MODE"
                )

            usuarios_destino = _leer_usuarios(connection, "el destino")
            plan = planificar_importacion(
                usuarios_origen,
                usuarios_destino,
            )

            if dry_run:
                return ResultadoImportacion(
                    plan=plan,
                    cantidad_final=plan.cantidad_origen,
                    proximo_id=None,
                )

            if plan.usuarios_a_insertar:
                connection.execute(
                    INSERT_USER,
                    list(plan.usuarios_a_insertar),
                )

            usuarios_finales = _leer_usuarios(
                connection,
                "el destino después de importar",
            )
            verificacion = planificar_importacion(
                usuarios_origen,
                usuarios_finales,
            )

            if (
                len(usuarios_finales) != plan.cantidad_origen
                or verificacion.identicos != plan.cantidad_origen
            ):
                raise ImportacionError(
                    "La verificación final de usuarios no coincide con el origen."
                )

            if _leer_usuarios_origen(engine_origen) != usuarios_origen:
                raise ImportacionError(
                    "La fuente cambió durante la importación. "
                    "Se requiere congelar sus escrituras y volver a ejecutar."
                )

            proximo_id = _ajustar_secuencia(connection)

            return ResultadoImportacion(
                plan=plan,
                cantidad_final=len(usuarios_finales),
                proximo_id=proximo_id,
            )


def _crear_parser():
    parser = argparse.ArgumentParser(
        description=(
            "Importa usuarios desde ticketera_db hacia ticketera_gateway."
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
        resultado = importar_usuarios(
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
    print(f"Usuarios en origen: {resultado.plan.cantidad_origen}")
    print(f"Usuarios existentes e idénticos: {resultado.plan.identicos}")
    print(f"Usuarios a insertar: {len(resultado.plan.usuarios_a_insertar)}")
    print(f"Usuarios en destino antes: {resultado.plan.cantidad_destino}")

    if args.dry_run:
        print(
            "Usuarios esperados en destino después: "
            f"{resultado.cantidad_final}"
        )
        print("No se escribieron datos ni se modificó la secuencia.")
    else:
        print(f"Usuarios en destino después: {resultado.cantidad_final}")
        print(f"Próximo ID de usuario: {resultado.proximo_id}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
