from typing import Literal
from pydantic import BaseModel, Field, model_validator


class _SolicitudCompraBase(BaseModel):
    operation_id: str = Field(min_length=1)
    evento_id: int = Field(gt=0)
    asiento_id: int | None = Field(default=None, gt=0)
    zona_id: int | None = Field(default=None, gt=0)


class SolicitudCompra(_SolicitudCompraBase):
    @model_validator(mode="after")
    def validar_selector_unico(self):
        if (self.asiento_id is None) == (self.zona_id is None):
            raise ValueError(
                "Debe enviar exactamente uno de asiento_id o zona_id"
            )
        return self


class SolicitudCompraAgrupada(_SolicitudCompraBase):
    usar_saldo: bool = False
    medio_pago: Literal["credito", "debito", "transferencia", "efectivo", "saldo", "simulado"] = "simulado"
    asiento_ids: list[int] | None = Field(default=None, min_length=1)
    cantidad: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def validar_seleccion(self):
        if self.asiento_ids is not None:
            if (
                self.asiento_id is not None
                or self.zona_id is not None
                or self.cantidad is not None
            ):
                raise ValueError(
                    "asiento_ids no se combina con asiento_id, zona_id o cantidad"
                )
            if any(asiento_id <= 0 for asiento_id in self.asiento_ids):
                raise ValueError("Todos los identificadores deben ser positivos")
            if len(set(self.asiento_ids)) != len(self.asiento_ids):
                raise ValueError("No se permiten asientos repetidos")
            return self

        if self.asiento_id is not None:
            if self.zona_id is not None or self.cantidad is not None:
                raise ValueError(
                    "asiento_id no se combina con zona_id o cantidad"
                )
            return self

        if self.zona_id is not None:
            return self

        raise ValueError(
            "Debe indicar asiento_id, asiento_ids o zona_id"
        )
