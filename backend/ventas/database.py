import os

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker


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
