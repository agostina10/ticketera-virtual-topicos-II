from pydantic import BaseModel, Field, model_validator


class SolicitudCompra(BaseModel):
    operation_id: str = Field(min_length=1)
    evento_id: int = Field(gt=0)
    asiento_id: int | None = Field(default=None, gt=0)
    zona_id: int | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def validar_selector_unico(self):
        if (self.asiento_id is None) == (self.zona_id is None):
            raise ValueError(
                "Debe enviar exactamente uno de asiento_id o zona_id"
            )
        return self
