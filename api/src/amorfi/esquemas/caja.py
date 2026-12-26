"""La forma de los datos de la caja y los gastos: lo que entra y lo que sale."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from amorfi.esquemas.comun import Monto, Precio, TextoSinEspaciosEnLosBordes
from amorfi.modelos import MedioDePago

# --- Lo que entra ---


class DatosDeApertura(BaseModel):
    """Con cuánto se empieza la jornada en cada medio."""

    model_config = ConfigDict(extra="forbid")

    efectivo_inicial: Monto
    transferencia_inicial: Monto  # el saldo de Mercado Pago


class DatosDeGastoNuevo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    descripcion: TextoSinEspaciosEnLosBordes = Field(min_length=1, max_length=200)
    monto: Precio
    medio: MedioDePago


# --- Lo que sale ---


class GastoDetalle(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    caja_id: int
    creado_en: datetime
    usuario_id: int
    descripcion: str
    monto: int
    medio: MedioDePago
    anulado: bool
    anulado_en: datetime | None
    anulado_por_id: int | None


class CajaDetalle(BaseModel):
    """La caja con sus números y sus gastos (también los anulados, marcados)."""

    id: int
    abierta: bool
    abierta_en: datetime
    abierta_por_id: int
    efectivo_inicial: int
    transferencia_inicial: int
    cerrada_en: datetime | None
    cerrada_por_id: int | None

    cantidad_de_ventas: int
    ventas_efectivo: int
    ventas_transferencia: int
    ventas_credito: int  # entra a Mercado Pago: suma a transferencia_esperada
    total_vendido: int
    gastos_efectivo: int
    gastos_transferencia: int
    efectivo_esperado: int
    transferencia_esperada: int

    gastos: list[GastoDetalle]
