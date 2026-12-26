"""La forma de los datos de las ventas: lo que entra y lo que sale."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from amorfi.esquemas.comun import (
    Cantidad,
    Identificador,
    Monto,
    Precio,
    TextoSinEspaciosEnLosBordes,
)
from amorfi.modelos import FormaDePizza, MedioDePrecios, TipoDeItem

# --- Lo que entra ---


class ItemDeProductoNuevo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tipo: Literal["producto"]
    producto_id: Identificador
    cantidad: Cantidad = 1
    forma: FormaDePizza | None = None  # obligatoria en las pizzas (lo controla el servicio)


class ItemMitiMitiNuevo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tipo: Literal["miti_miti"]
    producto_id: Identificador
    segundo_producto_id: Identificador
    cantidad: Cantidad = 1
    forma: FormaDePizza | None = None  # obligatoria (lo controla el servicio)


class ItemLibreNuevo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tipo: Literal["libre"]
    nombre: TextoSinEspaciosEnLosBordes = Field(min_length=1, max_length=100)
    precio: Precio
    cantidad: Cantidad = 1


# El campo "tipo" dice cuál de los tres es: Pydantic valida cada ítem con su esquema.
type ItemNuevo = Annotated[
    ItemDeProductoNuevo | ItemMitiMitiNuevo | ItemLibreNuevo, Field(discriminator="tipo")
]


class DatosDeVentaNueva(BaseModel):
    """Lo que manda el front para registrar una venta."""

    model_config = ConfigDict(extra="forbid")

    medio_de_precios: MedioDePrecios
    items: list[ItemNuevo] = Field(min_length=1, max_length=100)
    pagado_efectivo: Monto
    pagado_transferencia: Monto
    pagado_credito: Monto = 0  # solo con medio_de_precios "credito"
    descuento: Monto = 0
    cliente: TextoSinEspaciosEnLosBordes | None = Field(default=None, max_length=100)
    nota: TextoSinEspaciosEnLosBordes | None = Field(default=None, max_length=300)


class DatosDeCotizacion(BaseModel):
    """Lo que manda el front para saber cuánto sale un pedido (sin guardarlo)."""

    model_config = ConfigDict(extra="forbid")

    medio_de_precios: MedioDePrecios
    items: list[ItemNuevo] = Field(min_length=1, max_length=100)
    descuento: Monto = 0


# --- Lo que sale ---


class ItemDetalle(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tipo: TipoDeItem
    producto_id: int | None
    segundo_producto_id: int | None
    nombre: str
    forma: FormaDePizza | None
    cantidad: int
    precio_unitario: int
    subtotal: int


class PromoAplicadaDetalle(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    promo_id: int
    nombre: str
    veces: int
    ahorro: int


class VentaDetalle(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    creada_en: datetime
    usuario_id: int
    caja_id: int
    medio_de_precios: MedioDePrecios
    subtotal: int
    descuento_promos: int
    descuento: int
    total: int
    pagado_efectivo: int
    pagado_transferencia: int
    pagado_credito: int
    cliente: str | None
    nota: str | None
    anulada: bool
    anulada_en: datetime | None
    anulada_por_id: int | None
    items: list[ItemDetalle]
    promos_aplicadas: list[PromoAplicadaDetalle]


class ItemCotizado(BaseModel):
    """Un ítem de la cotización: como ItemDetalle, pero sin id (no está guardado)."""

    model_config = ConfigDict(from_attributes=True)

    tipo: TipoDeItem
    producto_id: int | None
    segundo_producto_id: int | None
    nombre: str
    forma: FormaDePizza | None
    cantidad: int
    precio_unitario: int
    subtotal: int


class CotizacionDetalle(BaseModel):
    medio_de_precios: MedioDePrecios
    subtotal: int
    descuento_promos: int
    descuento: int
    total: int
    items: list[ItemCotizado]
    promos_aplicadas: list[PromoAplicadaDetalle]
