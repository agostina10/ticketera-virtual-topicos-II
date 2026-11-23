from enum import Enum
from pydantic import BaseModel, EmailStr, Field


class RolUsuario(str, Enum):
    ADMINISTRADOR = "administrador"
    EVENT_OWNER = "event_owner"
    CLIENTE = "cliente"


class Usuario(BaseModel):
    nombre: str
    email: EmailStr
    contrasena: str = Field(min_length=8)


class UsuarioAdministrado(Usuario):
    rol: RolUsuario


class InicioSesion(BaseModel):
    email: EmailStr
    contrasena: str