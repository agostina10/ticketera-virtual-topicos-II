from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field, model_validator
from typing import List, Optional


class ZonaCapacidad(BaseModel):
    nombre: str = Field(min_length=1)
    capacidad: int = Field(gt=0)
    precio_unitario: Decimal | None = Field(default=None, gt=0)


class CrearEvento(BaseModel):
    nombre: str = Field(min_length=1)
    descripcion: str
    fecha: datetime
    lugar: str = Field(min_length=1)
    ciudad: str = Field(default="CABA", min_length=1)
    categoria: str = Field(default="Música en vivo", min_length=1)
    precio: float = Field(default=150, gt=0)
    imagen: str | None = None
    capacidad: int = Field(default=100, gt=0)
    modalidad: str = Field(default="numerada")
    asientos: Optional[List[str]] = None
    zonas: Optional[List[ZonaCapacidad]] = None


class ActualizarEvento(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str | None = Field(default=None, min_length=1)
    descripcion: str | None = None
    fecha: datetime | None = None
    lugar: str | None = Field(default=None, min_length=1)
    ciudad: str | None = Field(default=None, min_length=1)
    categoria: str | None = Field(default=None, min_length=1)
    imagen: str | None = None

    @model_validator(mode="after")
    def validar_cambios(self):
        if not self.model_fields_set:
            raise ValueError("Indicá al menos un campo para actualizar")

        for campo in (
            "nombre",
            "lugar",
            "ciudad",
            "categoria",
        ):
            valor = getattr(self, campo)
            if campo in self.model_fields_set and valor is None:
                raise ValueError(f"El campo {campo} no puede ser nulo")
            if valor is not None:
                valor = valor.strip()
                if not valor:
                    raise ValueError(f"El campo {campo} no puede estar vacío")
                setattr(self, campo, valor)

        return self