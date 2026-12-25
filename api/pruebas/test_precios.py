"""Pruebas de las reglas de precio (funciones puras: no usan la base)."""

import pytest

from amorfi.modelos import MedioDePago
from amorfi.servicios.precios import (
    DescuentoInvalido,
    PagoInvalido,
    calcular_total,
    controlar_pagos,
    precio_miti_miti,
    precio_segun_medio,
)


@pytest.mark.parametrize(
    ("medio", "esperado"), [(MedioDePago.EFECTIVO, 8000), (MedioDePago.TRANSFERENCIA, 8500)]
)
def test_precio_segun_medio(medio: MedioDePago, esperado: int) -> None:
    assert precio_segun_medio(8000, 8500, medio) == esperado


@pytest.mark.parametrize(
    ("primera", "segunda", "esperado"),
    [
        (8000, 9000, 8500),  # 4000 + 4500 = 8500: ya es múltiplo de 500
        (8000, 8500, 8500),  # 4000 + 4250 = 8250 -> sube a 8500
        (8000, 8000, 8000),  # dos mitades iguales: la pizza entera
        (9500, 13500, 11500),  # 4750 + 6750 = 11500
        (10500, 13500, 12000),  # 5250 + 6750 = 12000
        (8500, 10000, 9500),  # 4250 + 5000 = 9250 -> sube a 9500
        (8000, 8001, 8500),  # apenas pasa: igual sube (nunca se redondea para abajo)
    ],
)
def test_precio_miti_miti(primera: int, segunda: int, esperado: int) -> None:
    assert precio_miti_miti(primera, segunda) == esperado


def test_el_miti_miti_no_depende_del_orden() -> None:
    assert precio_miti_miti(8000, 8500) == precio_miti_miti(8500, 8000)


@pytest.mark.parametrize(
    ("subtotal", "descuento", "esperado"), [(20000, 0, 20000), (20500, 500, 20000), (5000, 5000, 0)]
)
def test_calcular_total(subtotal: int, descuento: int, esperado: int) -> None:
    assert calcular_total(subtotal, descuento) == esperado


@pytest.mark.parametrize("descuento", [-1, 20001])
def test_el_descuento_no_puede_ser_negativo_ni_mayor_que_el_subtotal(descuento: int) -> None:
    with pytest.raises(DescuentoInvalido):
        calcular_total(20000, descuento)


@pytest.mark.parametrize(("efectivo", "transferencia"), [(20000, 0), (0, 20000), (12000, 8000)])
def test_pagos_que_suman_el_total(efectivo: int, transferencia: int) -> None:
    controlar_pagos(20000, efectivo, transferencia)  # no lanza ningún error


@pytest.mark.parametrize(
    ("efectivo", "transferencia"),
    [(10000, 0), (15000, 8000), (25000, -5000)],
    ids=["falta", "sobra", "negativo"],
)
def test_pagos_invalidos(efectivo: int, transferencia: int) -> None:
    with pytest.raises(PagoInvalido, match=r"\$20000"):
        controlar_pagos(20000, efectivo, transferencia)
