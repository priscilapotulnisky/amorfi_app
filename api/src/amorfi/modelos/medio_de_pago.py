"""Los medios de pago (de la caja y los gastos) y los medios de precios (de las ventas)."""

from enum import StrEnum


class MedioDePago(StrEnum):
    """Dónde está la plata: en efectivo o en Mercado Pago (los gastos y la caja)."""

    EFECTIVO = "efectivo"
    TRANSFERENCIA = "transferencia"


class MedioDePrecios(StrEnum):
    """Con qué precios se cobra una venta. Crédito: el de transferencia + 10%."""

    EFECTIVO = "efectivo"
    TRANSFERENCIA = "transferencia"
    CREDITO = "credito"
