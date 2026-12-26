"""Las reglas de cálculo de precios de una venta.

Son funciones puras: reciben números y devuelven números, sin tocar la base de datos.
Así se pueden probar solas, con muchos casos y en milisegundos.
Las promos y la docena se suman en la etapa 5.
"""

from amorfi.modelos import MedioDePrecios

# El miti miti se redondea hacia arriba a un múltiplo de este valor.
MULTIPLO_MITI_MITI = 500

# Con crédito se cobra el precio de transferencia más este porcentaje.
RECARGO_CREDITO = 10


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
        super().__init__(f"Lo pagado tiene que sumar ${total}.")
        self.total = total


class PagoConCreditoInvalido(ErrorDeVenta):
    """El crédito y los precios de crédito no van juntos."""

    codigo = "pago_con_credito_invalido"


def con_recargo_de_credito(precio: int) -> int:
    """El precio de transferencia más el 10% del crédito, redondeado al peso.

    Ejemplo: $8500 -> $9350. Con enteros (sin decimales): * 110 / 100, y el + 50 hace que
    la mitad de un peso redondee hacia arriba.
    """
    return (precio * (100 + RECARGO_CREDITO) + 50) // 100


def precio_segun_medio(
    precio_efectivo: int, precio_transferencia: int, medio: MedioDePrecios
) -> int:
    """El precio que se cobra de un producto según con qué precios se cobra la venta."""
    if medio is MedioDePrecios.EFECTIVO:
        return precio_efectivo
    if medio is MedioDePrecios.CREDITO:
        return con_recargo_de_credito(precio_transferencia)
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


def controlar_pagos(
    total: int,
    medio: MedioDePrecios,
    pagado_efectivo: int,
    pagado_transferencia: int,
    pagado_credito: int = 0,
) -> None:
    """Controla cómo se paga la venta.

    Lanza PagoInvalido si algún monto es negativo o si no suman exactamente el total, y
    PagoConCreditoInvalido si se paga con crédito sin los precios de crédito, o si con
    los precios de crédito no se paga nada con crédito.
    """
    pagos = (pagado_efectivo, pagado_transferencia, pagado_credito)
    if any(pago < 0 for pago in pagos) or sum(pagos) != total:
        raise PagoInvalido(total)
    if pagado_credito > 0 and medio is not MedioDePrecios.CREDITO:
        raise PagoConCreditoInvalido("Para pagar con crédito, la venta va con precios de crédito.")
    if medio is MedioDePrecios.CREDITO and pagado_credito == 0 and total > 0:
        raise PagoConCreditoInvalido(
            "Con precios de crédito, una parte (o todo) se paga con crédito."
        )
