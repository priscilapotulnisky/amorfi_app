"""La forma de los datos de stock y producción: lo que entra y lo que sale."""

from pydantic import BaseModel, ConfigDict, Field

from amorfi.esquemas.comun import Cantidad, Identificador
from amorfi.modelos import Categoria


class ItemDeProduccionNuevo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    producto_id: Identificador
    cantidad: Cantidad


class DatosDeProduccion(BaseModel):
    """Lo que se cocinó: ej. {"items": [{"producto_id": 3, "cantidad": 20}, ...]}."""

    model_config = ConfigDict(extra="forbid")

    items: list[ItemDeProduccionNuevo] = Field(min_length=1, max_length=100)


class StockDetalle(BaseModel):
    producto_id: int
    nombre: str
    categoria: Categoria
    cantidad: int
