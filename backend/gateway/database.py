import os

from sqlalchemy import create_engine, select
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from .models import Usuario


def obtener_gateway_database_url():
    url = os.environ.get("GATEWAY_DATABASE_URL")

    if not url:
        raise RuntimeError(
            "Falta configurar GATEWAY_DATABASE_URL."
        )

    if make_url(url).get_backend_name() != "postgresql":
        raise RuntimeError(
            "GATEWAY_DATABASE_URL debe apuntar a PostgreSQL."
        )

    return url


GATEWAY_DATABASE_URL = obtener_gateway_database_url()

engine = create_engine(
    GATEWAY_DATABASE_URL,
    pool_pre_ping=True
)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False
)


def conectar():
    return engine.connect()


def buscar_usuario_por_email(email):
    with SessionLocal() as session:
        usuario = session.execute(
            select(
                Usuario.id,
                Usuario.nombre,
                Usuario.email,
                Usuario.rol,
                Usuario.contrasena_hash,
            ).where(Usuario.email == email)
        ).first()

        return tuple(usuario) if usuario else None


def guardar_usuario(nombre, email, rol, contrasena_hash):
    with SessionLocal.begin() as session:
        session.add(
            Usuario(
                nombre=nombre,
                email=email,
                rol=rol,
                contrasena_hash=contrasena_hash,
            )
        )
