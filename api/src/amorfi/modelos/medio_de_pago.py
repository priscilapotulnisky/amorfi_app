"""Los medios de pago. Deciden qué precio de la carta se cobra."""

from enum import StrEnum


class MedioDePago(StrEnum):
    EFECTIVO = "efectivo"
    TRANSFERENCIA = "transferencia"
