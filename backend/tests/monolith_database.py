import os

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError, SQLAlchemyError


DATABASE_NAME = "ticketera_db_test"
URL_ENVIRONMENT_VARIABLE = "TICKETERA_MONOLITH_TEST_DATABASE_URL"


def obtener_url_monolito_aislado():
    url = os.environ.get(URL_ENVIRONMENT_VARIABLE)
    if not url:
        pytest.skip(
            f"Se requiere {URL_ENVIRONMENT_VARIABLE} para ejecutar las pruebas heredadas",
            allow_module_level=True,
        )

    try:
        database_url = make_url(url)
    except (ArgumentError, TypeError, ValueError):
        pytest.fail(
            f"{URL_ENVIRONMENT_VARIABLE} no contiene una URL válida"
        )

    if database_url.get_backend_name() != "postgresql":
        pytest.fail(
            "Las pruebas heredadas requieren un backend PostgreSQL aislado"
        )
    if database_url.database != DATABASE_NAME:
        pytest.fail(
            f"Las pruebas heredadas solo pueden usar {DATABASE_NAME}"
        )
    return url


def verificar_base_actual(connection):
    try:
        actual = connection.execute(
            text("SELECT current_database()")
        ).scalar_one()
    except SQLAlchemyError:
        pytest.fail(
            f"No se pudo verificar la conexión a {DATABASE_NAME}"
        )
    if actual != DATABASE_NAME:
        pytest.fail(
            f"La conexión efectiva no apunta a {DATABASE_NAME}"
        )


def configurar_base_monolito_aislada():
    url = obtener_url_monolito_aislado()
    engine = None
    try:
        engine = create_engine(url, pool_pre_ping=True)
        with engine.connect() as connection:
            verificar_base_actual(connection)
    except SQLAlchemyError:
        pytest.fail(
            f"No se pudo verificar la conexión a {DATABASE_NAME}"
        )
    finally:
        if engine is not None:
            engine.dispose()
    os.environ["DATABASE_URL"] = url
