"""La forma de los datos del catálogo: lo que entra y lo que sale."""

from pydantic import BaseModel, ConfigDict, Field

from amorfi.esquemas.comun import Precio, TextoSinEspaciosEnLosBordes
from amorfi.modelos import Categoria


class DatosDeProductoNuevo(BaseModel):
    """Lo que manda el front para crear un producto."""

    model_config = ConfigDict(extra="forbid")

    nombre: TextoSinEspaciosEnLosBordes = Field(min_length=1, max_length=100)
    descripcion: TextoSinEspaciosEnLosBordes | None = Field(default=None, max_length=300)
    categoria: Categoria
    precio_efectivo: Precio
    precio_transferencia: Precio


class ProductoDetalle(BaseModel):
    """Lo que la API devuelve de cada producto."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    descripcion: str | None
    categoria: Categoria
    precio_efectivo: int
    precio_transferencia: int
    activo: bool
