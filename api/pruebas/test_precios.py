"""Pruebas de las reglas de precio (funciones puras: no usan la base)."""

import pytest

from amorfi.modelos import MedioDePrecios
from amorfi.servicios.precios import (
    DescuentoInvalido,
    PagoConCreditoInvalido,
    PagoInvalido,
    calcular_total,
    con_recargo_de_credito,
    controlar_pagos,
    precio_miti_miti,
    precio_segun_medio,
)


@pytest.mark.parametrize(
    ("medio", "esperado"),
    [
        (MedioDePrecios.EFECTIVO, 8000),
        (MedioDePrecios.TRANSFERENCIA, 8500),
        (MedioDePrecios.CREDITO, 9350),  # el de transferencia + 10%
    ],
)
def test_precio_segun_medio(medio: MedioDePrecios, esperado: int) -> None:
    assert precio_segun_medio(8000, 8500, medio) == esperado


@pytest.mark.parametrize(
    ("precio", "esperado"),
    [
        (8500, 9350),
        (2200, 2420),
        (6500, 7150),
        (23500, 25850),
        (15, 17),  # 16,5: la mitad de un peso redondea hacia arriba
        (14, 15),  # 15,4 -> 15
        (0, 0),
    ],
)
def test_el_recargo_de_credito_es_el_10_por_ciento_al_peso(precio: int, esperado: int) -> None:
    assert con_recargo_de_credito(precio) == esperado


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


EFECTIVO = MedioDePrecios.EFECTIVO
CREDITO = MedioDePrecios.CREDITO


@pytest.mark.parametrize(("efectivo", "transferencia"), [(20000, 0), (0, 20000), (12000, 8000)])
def test_pagos_que_suman_el_total(efectivo: int, transferencia: int) -> None:
    controlar_pagos(20000, EFECTIVO, efectivo, transferencia)  # no lanza ningún error


@pytest.mark.parametrize(
    ("efectivo", "transferencia", "credito"),
    [(0, 0, 22000), (10000, 0, 12000), (5000, 5000, 12000)],
    ids=["todo_credito", "efectivo_y_credito", "los_tres"],
)
def test_con_credito_los_tres_suman_el_total(
    efectivo: int, transferencia: int, credito: int
) -> None:
    controlar_pagos(22000, CREDITO, efectivo, transferencia, credito)  # no lanza ningún error


@pytest.mark.parametrize(
    ("efectivo", "transferencia", "credito"),
    [(10000, 0, 0), (15000, 8000, 0), (25000, -5000, 0), (10000, 0, 15000), (25000, 0, -5000)],
    ids=["falta", "sobra", "negativo", "sobra_con_credito", "credito_negativo"],
)
def test_pagos_invalidos(efectivo: int, transferencia: int, credito: int) -> None:
    with pytest.raises(PagoInvalido, match=r"\$20000"):
        controlar_pagos(20000, CREDITO, efectivo, transferencia, credito)


def test_pagar_con_credito_necesita_los_precios_de_credito() -> None:
    with pytest.raises(PagoConCreditoInvalido, match="precios de crédito"):
        controlar_pagos(20000, EFECTIVO, 10000, 0, 10000)


def test_con_los_precios_de_credito_algo_va_con_credito() -> None:
    with pytest.raises(PagoConCreditoInvalido, match="se paga con crédito"):
        controlar_pagos(20000, CREDITO, 20000, 0, 0)
