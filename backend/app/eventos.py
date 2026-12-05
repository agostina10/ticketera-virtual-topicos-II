from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field, model_validator
from typing import List, Optional


class ZonaCapacidad(BaseModel):
    nombre: str = Field(min_length=1)
    capacidad: int = Field(gt=0)
    precio_unitario: Decimal | None = Field(default=None, gt=0)


class AsientoConfigurado(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    nombre: str = Field(min_length=1)
    fila: str = Field(min_length=1)
    posicion: int = Field(gt=0)
    categoria: str = Field(min_length=1)
    precio_unitario: Decimal = Field(gt=0, max_digits=10, decimal_places=2)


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
    asientos_detallados: Optional[List[AsientoConfigurado]] = None

    @model_validator(mode="after")
    def validar_asientos_detallados(self):
        if self.asientos_detallados is None:
            return self
        if not self.asientos_detallados:
            raise ValueError("Indicá al menos un asiento configurado")
        if self.modalidad != "numerada":
            raise ValueError("Los asientos configurados requieren modalidad numerada")
        if self.asientos or self.zonas:
            raise ValueError("No combines asientos configurados con inventario anterior o zonas")
        nombres = [a.nombre for a in self.asientos_detallados]
        ubicaciones = [(a.fila, a.posicion) for a in self.asientos_detallados]
        if len(set(nombres)) != len(nombres):
            raise ValueError("Los nombres de los asientos deben ser únicos")
        if len(set(ubicaciones)) != len(ubicaciones):
            raise ValueError("Las ubicaciones de los asientos deben ser únicas")
        if len(nombres) != self.capacidad:
            raise ValueError("La capacidad debe coincidir con la cantidad de asientos configurados")
        return self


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
        if "fecha" in self.model_fields_set and self.fecha is None:
            raise ValueError("La fecha no puede ser nula")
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