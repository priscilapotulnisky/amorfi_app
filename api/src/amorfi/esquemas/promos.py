"""La forma de los datos de las promos: lo que entra y lo que sale."""

from pydantic import BaseModel, ConfigDict, model_validator

from amorfi.esquemas.comun import Precio
from amorfi.modelos import Categoria


class DatosDeCambioDePromo(BaseModel):
    """Lo que manda el front para cambiar una promo: solo lo que cambia.

    "precio_transferencia": null deja la promo sin precio por transferencia.
    """

    model_config = ConfigDict(extra="forbid")

    precio_efectivo: Precio | None = None
    precio_transferencia: Precio | None = None
    activo: bool | None = None

    @model_validator(mode="after")
    def controlar_los_cambios(self) -> "DatosDeCambioDePromo":
        if not self.model_fields_set:
            raise ValueError("No se indicó ningún cambio.")
        # Solo el precio por transferencia puede ir en null (los otros, no).
        for campo in ("precio_efectivo", "activo"):
            if campo in self.model_fields_set and getattr(self, campo) is None:
                raise ValueError(f"{campo} no puede ser null.")
        return self


class ComponenteDetalle(BaseModel):
    producto_id: int | None
    categoria: Categoria | None
    cantidad: int


class PromoDetalle(BaseModel):
    id: int
    nombre: str
    descripcion: str  # ej.: "2 x Muzzarella + 1 x Especial"
    precio_efectivo: int
    precio_transferencia: int | None
    activo: bool
    componentes: list[ComponenteDetalle]
