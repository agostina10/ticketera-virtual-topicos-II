from enum import Enum
import re
from pydantic import BaseModel, EmailStr, Field, model_validator


class RolUsuario(str, Enum):
    ADMINISTRADOR = "administrador"
    EVENT_OWNER = "event_owner"
    CLIENTE = "cliente"


DOMINIOS_INSTITUCIONALES = {
    "administrador.tkt.com": RolUsuario.ADMINISTRADOR,
    "organizador.tkt.com": RolUsuario.EVENT_OWNER,
}


def obtener_dominio_email(email: str) -> str:
    return str(email).strip().lower().rsplit("@", 1)[-1]


def es_email_institucional(email: str) -> bool:
    return obtener_dominio_email(email) in DOMINIOS_INSTITUCIONALES


def validar_rol_para_email(
    email: str,
    rol: RolUsuario,
    *,
    permitir_cliente_institucional: bool = False,
) -> None:
    dominio = obtener_dominio_email(email)

    if rol == RolUsuario.ADMINISTRADOR:
        if dominio != "administrador.tkt.com":
            raise ValueError(
                "El rol administrador requiere un correo @administrador.tkt.com"
            )
        return

    if rol == RolUsuario.EVENT_OWNER:
        if dominio != "organizador.tkt.com":
            raise ValueError(
                "El rol organizador requiere un correo @organizador.tkt.com"
            )
        return

    if not permitir_cliente_institucional and es_email_institucional(email):
        raise ValueError(
            "Las cuentas cliente nuevas requieren un correo no institucional"
        )


class Usuario(BaseModel):
    nombre: str = Field(min_length=2, max_length=120)
    email: EmailStr
    contrasena: str = Field(min_length=8)
    confirmar_contrasena: str

    @model_validator(mode="after")
    def validar_cuenta(self):
        nombre = self.nombre.strip()

        if not nombre:
            raise ValueError("El nombre es obligatorio")

        contrasena = self.contrasena

        if len(contrasena) < 8:
            raise ValueError("La contraseña debe tener al menos 8 caracteres")

        if not re.search(r"[A-Za-z]", contrasena) or not re.search(r"\d", contrasena):
            raise ValueError("La contraseña debe incluir letras y números")

        if self.confirmar_contrasena is not None and contrasena != self.confirmar_contrasena:
            raise ValueError("Las contraseñas no coinciden")

        self.nombre = nombre
        self.email = str(self.email).strip().lower()

        return self


class UsuarioAdministrado(Usuario):
    confirmar_contrasena: str | None = None
    rol: RolUsuario


class InicioSesion(BaseModel):
    email: EmailStr
    contrasena: str