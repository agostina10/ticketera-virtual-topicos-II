from datetime import datetime
from pydantic import BaseModel, Field
from typing import List, Optional


class ZonaCapacidad(BaseModel):
    nombre: str = Field(min_length=1)
    capacidad: int = Field(gt=0)


class CrearEvento(BaseModel):
    nombre: str = Field(min_length=1)
    descripcion: str
    fecha: datetime
    lugar: str = Field(min_length=1)
    asientos: Optional[List[str]] = None
    zonas: Optional[List[ZonaCapacidad]] = None