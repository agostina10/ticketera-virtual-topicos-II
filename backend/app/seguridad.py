import bcrypt
import jwt
import os
from datetime import datetime, timedelta, timezone
from fastapi import HTTPException


def generar_hash(contrasena: str) -> str:
    contrasena_bytes = contrasena.encode("utf-8")
    hash_bytes = bcrypt.hashpw(
        contrasena_bytes,
        bcrypt.gensalt()
    )
    return hash_bytes.decode("utf-8")


def verificar_contrasena(contrasena: str, hash_guardado: str) -> bool:
    return bcrypt.checkpw(
        contrasena.encode("utf-8"),
        hash_guardado.encode("utf-8")
    )


def generar_token(id_usuario: int, rol: str) -> str:
    clave_secreta = os.environ.get("JWT_SECRET_KEY")

    if not clave_secreta:
        raise RuntimeError(
            "Falta configurar JWT_SECRET_KEY"
        )

    ahora = datetime.now(timezone.utc)

    datos = {
        "sub": str(id_usuario),
        "rol": rol,
        "iat": ahora,
        "exp": ahora + timedelta(hours=1)
    }

    return jwt.encode(
        datos,
        clave_secreta,
        algorithm="HS256"
    )


def verificar_token(token: str) -> dict:
    clave_secreta = os.environ.get("JWT_SECRET_KEY")

    if not clave_secreta:
        raise RuntimeError(
            "Falta configurar JWT_SECRET_KEY"
        )

    try:
        datos = jwt.decode(
            token,
            clave_secreta,
            algorithms=["HS256"]
        )

        if not datos.get("sub") or not datos.get("rol"):
            raise jwt.InvalidTokenError()

        return datos

    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=401,
            detail="Token inválido o vencido"
        )