
import os
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import IntegrityError


class EventoSinInventarioError(Exception):
    pass


# --------------------------------------------------
# CONFIGURACIÓN DE POSTGRESQL
# --------------------------------------------------

def obtener_database_url():
    """
    Obtiene DATABASE_URL del entorno o del archivo .env.
    """

    url = os.environ.get("DATABASE_URL")

    if url:
        return url

    ruta_env = Path(__file__).resolve().parent.parent / ".env"

    if ruta_env.exists():
        for linea in ruta_env.read_text(encoding="utf-8").splitlines():
            if linea.strip().startswith("DATABASE_URL="):
                return linea.split("=", 1)[1].strip().strip('"').strip("'")

    raise RuntimeError(
        "No se encontró DATABASE_URL. Revisá el archivo .env."
    )


DATABASE_URL = obtener_database_url()

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False
)


def conectar():
    """Abre una conexión SQLAlchemy a PostgreSQL."""
    return engine.connect()


# --------------------------------------------------
# USUARIOS
# --------------------------------------------------

def crear_tabla_usuarios():
    """Las tablas se administran mediante Alembic."""
    with engine.connect() as conexion:
        conexion.execute(text("SELECT 1"))


def guardar_usuario(nombre, email, rol, contrasena_hash):
    with SessionLocal.begin() as session:
        session.execute(
            text("""
                INSERT INTO usuarios
                (nombre, email, rol, contrasena_hash)
                VALUES
                (:nombre, :email, :rol, :contrasena_hash)
            """),
            {
                "nombre": nombre,
                "email": email,
                "rol": rol,
                "contrasena_hash": contrasena_hash
            }
        )


def buscar_usuario_por_email(email):
    with SessionLocal() as session:
        fila = session.execute(
            text("""
                SELECT id, nombre, email, rol, contrasena_hash
                FROM usuarios
                WHERE email = :email
            """),
            {"email": email}
        ).mappings().first()

        return tuple(fila.values()) if fila else None


# --------------------------------------------------
# EVENTOS
# --------------------------------------------------

def crear_tabla_eventos():
    """Las tablas se administran mediante Alembic."""
    with engine.connect() as conexion:
        conexion.execute(text("SELECT 1"))


def guardar_evento(nombre, descripcion, fecha, lugar, organizador_id):
    with SessionLocal.begin() as session:
        resultado = session.execute(
            text("""
                INSERT INTO eventos
                (nombre, descripcion, fecha, lugar, organizador_id, estado)
                VALUES
                (:nombre, :descripcion, :fecha, :lugar, :organizador_id, 'borrador')
                RETURNING id
            """),
            {
                "nombre": nombre,
                "descripcion": descripcion,
                "fecha": fecha,
                "lugar": lugar,
                "organizador_id": organizador_id
            }
        )

        return resultado.scalar_one()


def eliminar_evento(evento_id):
    with SessionLocal.begin() as session:
        session.execute(
            text("DELETE FROM eventos WHERE id = :evento_id"),
            {"evento_id": evento_id}
        )


def publicar_evento(evento_id, organizador_id):
    with SessionLocal.begin() as session:

        evento = session.execute(
            text("""
                SELECT estado
                FROM eventos
                WHERE id = :evento_id
                AND organizador_id = :organizador_id
                FOR UPDATE
            """),
            {
                "evento_id": evento_id,
                "organizador_id": organizador_id
            }
        ).first()

        if evento is None or evento[0] != "borrador":
            return False

        tiene_inventario = session.execute(
            text("""
                SELECT EXISTS (
                    SELECT 1 FROM asientos
                    WHERE evento_id = :evento_id
                    AND estado = 'disponible'
                    UNION ALL
                    SELECT 1 FROM zonas
                    WHERE evento_id = :evento_id
                    AND disponible > 0
                )
            """),
            {"evento_id": evento_id}
        ).scalar_one()

        if not tiene_inventario:
            raise EventoSinInventarioError(
                "No se puede publicar un evento sin inventario disponible"
            )

        resultado = session.execute(
            text("""
                UPDATE eventos
                SET estado = 'publicado'
                WHERE id = :evento_id
                AND organizador_id = :organizador_id
                AND estado = 'borrador'
            """),
            {
                "evento_id": evento_id,
                "organizador_id": organizador_id
            }
        )

        return resultado.rowcount > 0


def consultar_eventos_publicados():
    with SessionLocal() as session:
        filas = session.execute(
            text("""
                SELECT id, nombre, descripcion, fecha, lugar
                FROM eventos
                WHERE estado = 'publicado'
                ORDER BY fecha ASC
            """)
        ).mappings().all()

        return [
            {
                "id": evento["id"],
                "nombre": evento["nombre"],
                "descripcion": evento["descripcion"],
                "fecha": evento["fecha"],
                "lugar": evento["lugar"]
            }
            for evento in filas
        ]


# --------------------------------------------------
# ASIENTOS, ZONAS Y COMPRAS
# --------------------------------------------------

def crear_tablas_compra():
    """Las tablas se administran mediante Alembic."""
    with engine.connect() as conexion:
        conexion.execute(text("SELECT 1"))


def registrar_inventario_evento(evento_id, asientos=None, zonas=None):
    with SessionLocal.begin() as session:

        nombres_asientos = set()

        for nombre in asientos or []:
            nombre_normalizado = nombre.strip()

            if not nombre_normalizado:
                raise ValueError(
                    "Los nombres de asiento no pueden estar vacíos"
                )

            if nombre_normalizado in nombres_asientos:
                raise ValueError("No se permiten asientos duplicados")

            nombres_asientos.add(nombre_normalizado)

            session.execute(
                text("""
                    INSERT INTO asientos (evento_id, nombre, estado)
                    VALUES (:evento_id, :nombre, 'disponible')
                """),
                {
                    "evento_id": evento_id,
                    "nombre": nombre_normalizado
                }
            )

        nombres_zonas = set()

        for zona in zonas or []:
            nombre_normalizado = zona.nombre.strip()

            if not nombre_normalizado:
                raise ValueError(
                    "Los nombres de zona no pueden estar vacíos"
                )

            if nombre_normalizado in nombres_zonas:
                raise ValueError("No se permiten zonas duplicadas")

            if zona.capacidad < 0:
                raise ValueError("La capacidad no puede ser negativa")

            nombres_zonas.add(nombre_normalizado)

            session.execute(
                text("""
                    INSERT INTO zonas (
                        evento_id,
                        nombre,
                        disponibilidad_total,
                        disponible
                    )
                    VALUES (
                        :evento_id,
                        :nombre,
                        :capacidad,
                        :capacidad
                    )
                """),
                {
                    "evento_id": evento_id,
                    "nombre": nombre_normalizado,
                    "capacidad": zona.capacidad
                }
            )


# --------------------------------------------------
# IDEMPOTENCIA
# --------------------------------------------------

def buscar_compra_idempotente(cliente_id, operation_id):
    with SessionLocal() as session:
        fila = session.execute(
            text("""
                SELECT id, evento_id, tipo, asiento_id, zona_id, operation_id
                FROM compras
                WHERE cliente_id = :cliente_id
                AND operation_id = :operation_id
            """),
            {
                "cliente_id": cliente_id,
                "operation_id": operation_id
            }
        ).mappings().first()

        return dict(fila) if fila else None


# --------------------------------------------------
# PROCESAMIENTO DE COMPRAS
# --------------------------------------------------

def procesar_compra(
    cliente_id,
    operation_id,
    evento_id,
    asiento_id=None,
    zona_id=None
):
    if (asiento_id is None) == (zona_id is None):
        raise ValueError(
            "Debe indicar un asiento o una zona, pero no ambos"
        )

    try:
        with SessionLocal.begin() as session:

            existente = session.execute(
                text("""
                    SELECT id, evento_id, tipo, asiento_id, zona_id, operation_id
                    FROM compras
                    WHERE cliente_id = :cliente_id
                    AND operation_id = :operation_id
                """),
                {
                    "cliente_id": cliente_id,
                    "operation_id": operation_id
                }
            ).mappings().first()

            if existente:
                datos_coinciden = (
                    existente["evento_id"] == evento_id
                    and (
                        (
                            asiento_id is not None
                            and existente["tipo"] == "numerada"
                            and existente["asiento_id"] == asiento_id
                        )
                        or
                        (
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

            evento = session.execute(
                text("""
                    SELECT estado
                    FROM eventos
                    WHERE id = :evento_id
                    FOR UPDATE
                """),
                {"evento_id": evento_id}
            ).first()

            if evento is None:
                raise LookupError("Evento no encontrado")

            if evento[0] != "publicado":
                raise LookupError("El evento no está publicado")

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
        raise ValueError(
            "No se pudo registrar la compra: existe un conflicto de integridad"
        ) from error
