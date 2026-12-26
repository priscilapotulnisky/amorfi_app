"""La forma de los datos de los pedidos por cobrar: lo que entra y lo que sale."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from amorfi.esquemas.comun import Monto, TextoSinEspaciosEnLosBordes
from amorfi.esquemas.ventas import ItemNuevo, VentaDetalle
from amorfi.modelos import FormaDePizza, MedioDePrecios, TipoDeItem

# --- Lo que entra ---


class DatosDePedidoNuevo(BaseModel):
    """Un pedido para guardar (o los datos nuevos de uno que se edita). Los ítems son
    como los de una venta."""

    model_config = ConfigDict(extra="forbid")

    items: list[ItemNuevo] = Field(min_length=1, max_length=100)
    cliente: TextoSinEspaciosEnLosBordes | None = Field(default=None, max_length=100)
    nota: TextoSinEspaciosEnLosBordes | None = Field(default=None, max_length=300)


class DatosDeCobro(BaseModel):
    """Cómo se cobra un pedido (como en una venta, sin los ítems: son los del pedido)."""

    model_config = ConfigDict(extra="forbid")

    medio_de_precios: MedioDePrecios
    pagado_efectivo: Monto
    pagado_transferencia: Monto
    pagado_credito: Monto = 0
    descuento: Monto = 0


# --- Lo que sale ---


class ItemDePedidoDetalle(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tipo: TipoDeItem
    producto_id: int | None
    segundo_producto_id: int | None
    nombre: str | None  # solo en el ítem libre
    precio: int | None  # solo en el ítem libre
    forma: FormaDePizza | None
    cantidad: int


class PedidoDetalle(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    creado_en: datetime
    usuario_id: int
    cliente: str | None
    nota: str | None
    pendiente: bool
    cobrado_en: datetime | None
    venta_id: int | None
    cancelado_en: datetime | None
    items: list[ItemDePedidoDetalle]


class PedidoCobrado(BaseModel):
    """Al cobrar: el pedido (ya cobrado) y la venta que generó."""

    pedido: PedidoDetalle
    venta: VentaDetalle
