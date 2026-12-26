"""Las reglas de cálculo de precios de una venta.

Son funciones puras: reciben números y devuelven números, sin tocar la base de datos.
Así se pueden probar solas, con muchos casos y en milisegundos.
Las promos y la docena se suman en la etapa 5.
"""

from amorfi.modelos import MedioDePago

# El miti miti se redondea hacia arriba a un múltiplo de este valor.
MULTIPLO_MITI_MITI = 500


class ErrorDeVenta(Exception):
    """Base de los errores al armar una venta. "codigo" es el que recibe el front."""

    codigo = "venta_invalida"

    def extra(self) -> dict[str, object]:
        """Datos extra para la respuesta al front (la mayoría de los errores no tiene)."""
        return {}


class DescuentoInvalido(ErrorDeVenta):
    """El descuento es negativo o mayor que el subtotal."""

    codigo = "descuento_invalido"

    def __init__(self) -> None:
        super().__init__("El descuento no puede ser negativo ni mayor que el subtotal.")


class PagoInvalido(ErrorDeVenta):
    """Los montos pagados son negativos o no suman el total."""

    codigo = "pago_invalido"

    def __init__(self, total: int) -> None:
        super().__init__(f"Lo pagado en efectivo y por transferencia tiene que sumar ${total}.")
        self.total = total


def precio_segun_medio(
    precio_efectivo: int, precio_transferencia: int, medio_de_pago: MedioDePago
) -> int:
    """El precio que se cobra de un producto según con qué precios se cobra la venta."""
    if medio_de_pago is MedioDePago.EFECTIVO:
        return precio_efectivo
    return precio_transferencia


def precio_miti_miti(precio_primera_mitad: int, precio_segunda_mitad: int) -> int:
    """(Mitad de una + mitad de otra), redondeado hacia arriba a múltiplo de $500.

    Ejemplo: Muzzarella $8000 y Fugazzeta $8500 -> 4000 + 4250 = 8250 -> $8500.
    Se calcula con enteros (sin decimales) para que no haya errores de redondeo:
    (a + b) / 2 redondeado a múltiplos de 500 es lo mismo que (a + b) / 1000
    redondeado hacia arriba, por 500.
    """
    suma = precio_primera_mitad + precio_segunda_mitad
    multiplos = -(-suma // (2 * MULTIPLO_MITI_MITI))  # división redondeando hacia arriba
    return multiplos * MULTIPLO_MITI_MITI


def calcular_total(subtotal: int, descuento: int) -> int:
    """El total a cobrar: lo que queda (después de las promos) menos el descuento manual."""
    if descuento < 0 or descuento > subtotal:
        raise DescuentoInvalido()
    return subtotal - descuento


def controlar_pagos(total: int, pagado_efectivo: int, pagado_transferencia: int) -> None:
    """Lanza PagoInvalido si algún monto es negativo o si no suman exactamente el total."""
    if pagado_efectivo < 0 or pagado_transferencia < 0:
        raise PagoInvalido(total)
    if pagado_efectivo + pagado_transferencia != total:
        raise PagoInvalido(total)
