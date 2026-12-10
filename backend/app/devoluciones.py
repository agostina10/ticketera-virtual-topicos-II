from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class SolicitudDevolucion(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    operation_id: str = Field(min_length=1)
    compra_ids: list[int] = Field(min_length=1)
    motivo: str = Field(min_length=1)

    @field_validator("compra_ids")
    @classmethod
    def validar_compras_unicas(cls, compra_ids):
        if len(set(compra_ids)) != len(compra_ids):
            raise ValueError("No se permiten entradas repetidas")
        return compra_ids


class DecisionDevolucion(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    decision: Literal["aprobada", "rechazada"]
    motivo: str = Field(min_length=1)