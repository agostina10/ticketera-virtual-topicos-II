import os

from sqlalchemy import create_engine, func, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from datetime import datetime, timedelta, timezone
from secrets import token_urlsafe
from hashlib import sha256

from .models import PasswordResetToken, Usuario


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
    email = str(email).strip().lower()
    with SessionLocal() as session:
        usuario = session.execute(
            select(
                Usuario.id,
                Usuario.nombre,
                Usuario.email,
                Usuario.rol,
                Usuario.contrasena_hash,
                Usuario.activo,
            ).where(Usuario.email == email)
        ).first()

        return tuple(usuario) if usuario else None


def buscar_usuario_por_id(usuario_id):
    with SessionLocal() as session:
        usuario = session.execute(
            select(
                Usuario.id,
                Usuario.nombre,
                Usuario.email,
                Usuario.rol,
                Usuario.contrasena_hash,
                Usuario.activo,
            ).where(Usuario.id == usuario_id)
        ).first()

        return tuple(usuario) if usuario else None


def listar_usuarios():
    with SessionLocal() as session:
        usuarios = session.execute(
            select(
                Usuario.id,
                Usuario.nombre,
                Usuario.email,
                Usuario.rol,
                Usuario.activo,
            )
            .order_by(Usuario.id)
        ).all()
        return [
            {
                "id": usuario.id,
                "nombre": usuario.nombre,
                "email": usuario.email,
                "rol": usuario.rol,
                "activo": usuario.activo,
            }
            for usuario in usuarios
        ]


def actualizar_rol_usuario(usuario_id, nuevo_rol, administrador_id):
    with SessionLocal.begin() as session:
        usuario = session.get(Usuario, usuario_id)
        if usuario is None:
            return None

        if usuario.id == administrador_id and nuevo_rol != "administrador":
            raise ValueError("No podés cambiar tu propio rol.")

        if (
            usuario.rol == "administrador"
            and usuario.activo
            and nuevo_rol != "administrador"
        ):
            cantidad_administradores = session.scalar(
                select(func.count())
                .select_from(Usuario)
                .where(
                    Usuario.rol == "administrador",
                    Usuario.activo.is_(True),
                )
            )
            if cantidad_administradores <= 1:
                raise ValueError(
                    "Debe quedar al menos un administrador activo en la plataforma."
                )

        usuario.rol = nuevo_rol
        return {
            "id": usuario.id,
            "nombre": usuario.nombre,
            "email": usuario.email,
            "rol": usuario.rol,
            "activo": usuario.activo,
        }


def guardar_usuario(nombre, email, rol, contrasena_hash):
    with SessionLocal.begin() as session:
        session.add(
            Usuario(
                nombre=nombre,
                email=email,
                rol=rol,
                contrasena_hash=contrasena_hash,
                activo=True,
            )
        )


def obtener_usuario_vigente(usuario_id):
    with SessionLocal() as session:
        usuario = session.get(Usuario, usuario_id)
        if usuario is None:
            return None
        return {
            "id": usuario.id,
            "rol": usuario.rol,
            "activo": usuario.activo,
        }


def actualizar_estado_usuario(usuario_id, activo, administrador_id):
    with SessionLocal.begin() as session:
        if session.get_bind().dialect.name == "postgresql":
            session.execute(text("SELECT pg_advisory_xact_lock(74104, 1)"))
        usuario = session.execute(
            select(Usuario).where(Usuario.id == usuario_id).with_for_update()
        ).scalar_one_or_none()
        if usuario is None:
            return None
        if usuario.id == administrador_id:
            raise ValueError("No podés cambiar el estado de tu propia cuenta.")
        if usuario.activo == activo:
            return {
                "id": usuario.id,
                "nombre": usuario.nombre,
                "email": usuario.email,
                "rol": usuario.rol,
                "activo": usuario.activo,
            }
        if usuario.rol == "administrador" and not activo:
            administradores_activos = session.scalar(
                select(func.count())
                .select_from(Usuario)
                .where(Usuario.rol == "administrador", Usuario.activo.is_(True))
            )
            if administradores_activos <= 1:
                raise ValueError(
                    "Debe quedar al menos un administrador activo en la plataforma."
                )
        usuario.activo = activo
        return {
            "id": usuario.id,
            "nombre": usuario.nombre,
            "email": usuario.email,
            "rol": usuario.rol,
            "activo": usuario.activo,
        }


def eliminar_usuario_sin_referencias(usuario_id, administrador_id):
    with SessionLocal.begin() as session:
        if session.get_bind().dialect.name == "postgresql":
            session.execute(text("SELECT pg_advisory_xact_lock(74104, 1)"))
        usuario = session.execute(
            select(Usuario).where(Usuario.id == usuario_id).with_for_update()
        ).scalar_one_or_none()
        if usuario is None:
            return None
        if usuario.id == administrador_id:
            raise ValueError("No podés eliminar tu propia cuenta.")
        if usuario.rol == "administrador" and usuario.activo:
            administradores_activos = session.scalar(
                select(func.count())
                .select_from(Usuario)
                .where(Usuario.rol == "administrador", Usuario.activo.is_(True))
            )
            if administradores_activos <= 1:
                raise ValueError(
                    "No se puede eliminar al último administrador activo."
                )
        session.delete(usuario)
        return True


def crear_token_recuperacion(email):
    email = str(email).strip().lower()
    usuario = buscar_usuario_por_email(email)
    if usuario is None:
        return None

    crudo = token_urlsafe(32)
    token_hash = sha256(crudo.encode("utf-8")).hexdigest()
    expires_at = (
        datetime.now(timezone.utc) + timedelta(minutes=30)
    ).isoformat()

    with SessionLocal.begin() as session:
        session.add(PasswordResetToken(
            usuario_id=usuario[0],
            token_hash=token_hash,
            expires_at=expires_at,
            used=False,
        ))
    return crudo


def consumir_token_recuperacion(crudo, nueva_contrasena_hash):
    token_hash = sha256(crudo.encode("utf-8")).hexdigest()
    now = datetime.now(timezone.utc)

    with SessionLocal.begin() as session:
        registro = session.execute(
            select(PasswordResetToken).where(
                PasswordResetToken.token_hash == token_hash,
                PasswordResetToken.used.is_(False),
            )
        ).scalars().first()
        if registro is None:
            return False

        expires_at = datetime.fromisoformat(registro.expires_at)
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at <= now:
            return False

        usuario = session.get(Usuario, registro.usuario_id)
        if usuario is None:
            return False
        usuario.contrasena_hash = nueva_contrasena_hash
        registro.used = True
        return True
