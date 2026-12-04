from enum import Enum
import re
from pydantic import BaseModel, EmailStr, Field, model_validator


class RolUsuario(str, Enum):
    ADMINISTRADOR = "administrador"
    EVENT_OWNER = "event_owner"
    CLIENTE = "cliente"


def determinar_rol_por_email(email: str) -> RolUsuario:
    dominio = str(email).strip().lower().rsplit("@", 1)[-1]
    return {
        "administrador.tkt.com": RolUsuario.ADMINISTRADOR,
        "organizador.tkt.com": RolUsuario.EVENT_OWNER,
    }.get(dominio, RolUsuario.CLIENTE)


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