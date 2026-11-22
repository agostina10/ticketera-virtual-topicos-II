
from enum import Enum
from pydantic import BaseModel, EmailStr, Field


class RolUsuario(str, Enum):
    ADMINISTRADOR = "administrador"
    EVENT_OWNER = "event_owner"
    CLIENTE = "cliente"


class Usuario(BaseModel):
    nombre: str
    email: EmailStr
    rol: RolUsuario
    contrasena: str = Field(min_length=8)

class InicioSesion(BaseModel):
    email: EmailStr
    contrasena: str
