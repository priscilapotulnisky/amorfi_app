"""La forma de los datos del catálogo: lo que entra y lo que sale."""

from pydantic import BaseModel, ConfigDict, Field, model_validator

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


class DatosDeCambioDeProducto(BaseModel):
    """Lo que manda el front para modificar un producto: solo los campos que cambian.

    Para borrar la descripción, se manda "". Entre qué categorías se puede cambiar lo
    controla el servicio.
    """

    model_config = ConfigDict(extra="forbid")

    nombre: TextoSinEspaciosEnLosBordes | None = Field(default=None, min_length=1, max_length=100)
    descripcion: TextoSinEspaciosEnLosBordes | None = Field(default=None, max_length=300)
    categoria: Categoria | None = None
    precio_efectivo: Precio | None = None
    precio_transferencia: Precio | None = None
    activo: bool | None = None

    @model_validator(mode="after")
    def controlar_que_haya_algun_cambio(self) -> "DatosDeCambioDeProducto":
        if all(valor is None for valor in self.model_dump().values()):
            raise ValueError("No se indicó ningún cambio.")
        return self


class DatosDeCambioDePrecios(BaseModel):
    """El precio nuevo para todos los productos activos de una categoría."""

    model_config = ConfigDict(extra="forbid")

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
