
import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import IntegrityError

from monolith_database import (
    obtener_url_monolito_aislado,
    verificar_base_actual,
)


@pytest.fixture
def conexion():
    url = obtener_url_monolito_aislado()
    engine = create_engine(url)

    try:
        with engine.connect() as conn:
            transaccion = conn.begin()
            try:
                verificar_base_actual(conn)
                yield conn
            finally:
                transaccion.rollback()
    finally:
        engine.dispose()


def test_email_duplicado(conexion):
    conexion.execute(
        text("""
            INSERT INTO usuarios (nombre, email, rol)
            VALUES ('Prueba', 'prueba@example.com', 'cliente')
        """)
    )

    with pytest.raises(IntegrityError):
        conexion.execute(
            text("""
                INSERT INTO usuarios (nombre, email, rol)
                VALUES ('Otra prueba', 'prueba@example.com', 'cliente')
            """)
        )


def crear_evento(conexion):
    usuario_id = conexion.execute(
        text("""
            INSERT INTO usuarios (nombre, email, rol)
            VALUES ('Organizador', 'organizador@example.com', 'event_owner')
            RETURNING id
        """)
    ).scalar_one()

    evento_id = conexion.execute(
        text("""
            INSERT INTO eventos
                (nombre, fecha, lugar, organizador_id)
            VALUES
                ('Evento de prueba', '2026-12-01', 'La Plata', :usuario_id)
            RETURNING id
        """),
        {"usuario_id": usuario_id},
    ).scalar_one()

    return evento_id


def test_asiento_duplicado(conexion):
    evento_id = crear_evento(conexion)

    conexion.execute(
        text("""
            INSERT INTO asientos (evento_id, nombre)
            VALUES (:evento_id, 'A1')
        """),
        {"evento_id": evento_id},
    )

    with pytest.raises(IntegrityError):
        conexion.execute(
            text("""
                INSERT INTO asientos (evento_id, nombre)
                VALUES (:evento_id, 'A1')
            """),
            {"evento_id": evento_id},
        )


def test_disponibilidad_invalida(conexion):
    evento_id = crear_evento(conexion)

    with pytest.raises(IntegrityError):
        conexion.execute(
            text("""
                INSERT INTO zonas
                    (evento_id, nombre, disponibilidad_total, disponible)
                VALUES
                    (:evento_id, 'General', 10, 15)
            """),
            {"evento_id": evento_id},
        )


def test_compra_duplicada(conexion):
    evento_id = crear_evento(conexion)

    cliente_id = conexion.execute(
        text("""
            INSERT INTO usuarios (nombre, email, rol)
            VALUES ('Cliente', 'cliente@example.com', 'cliente')
            RETURNING id
        """)
    ).scalar_one()

    zona_id = conexion.execute(
        text("""
            INSERT INTO zonas
                (evento_id, nombre, disponibilidad_total, disponible)
            VALUES
                (:evento_id, 'General', 10, 10)
            RETURNING id
        """),
        {"evento_id": evento_id},
    ).scalar_one()

    datos = {
        "evento_id": evento_id,
        "cliente_id": cliente_id,
        "zona_id": zona_id,
    }

    sentencia = text("""
        INSERT INTO compras
            (evento_id, cliente_id, tipo, zona_id, operation_id)
        VALUES
            (:evento_id, :cliente_id, 'no_numerada', :zona_id, 'op-prueba')
    """)

    conexion.execute(sentencia, datos)

    with pytest.raises(IntegrityError):
        conexion.execute(sentencia, datos)
