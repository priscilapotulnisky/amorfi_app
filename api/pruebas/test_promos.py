"""Pruebas del cálculo de la combinación de promos más barata (función pura).

Se usan las promos y los precios reales de la carta. Para que se lea fácil, las claves
son los nombres de las pizzas (en la app real son los ids de los productos).
"""

from collections import Counter

from amorfi.servicios.promos import (
    GRUPO_EMPANADAS_COMUNES as EMPANADAS,
)
from amorfi.servicios.promos import (
    Clave,
    PromoAplicada,
    PromoDisponible,
    mejor_combinacion,
)

PRECIOS_EFECTIVO = {
    "Muzzarella": 8000,
    "Especial": 9000,
    "Fugazzeta": 8500,
    "Calabresa": 10500,
    "Panceta": 10000,
    "Roquefort": 9500,
    "Napolitana": 9500,
    "Verdeo": 8500,
    "Espinaca": 9500,
    "4 quesos": 10000,
}
PRECIOS_TRANSFERENCIA = {nombre: precio + 500 for nombre, precio in PRECIOS_EFECTIVO.items()}
EMPANADA = 2200

# (id, nombre, componentes, precio en efectivo, precio por transferencia o None)
CARTA: list[tuple[int, str, dict[Clave, int], int, int | None]] = [
    (1, "Promo 1", {"Muzzarella": 2, "Especial": 1}, 22500, 23500),
    (2, "Promo 2", {"Muzzarella": 1, "Especial": 1, "Fugazzeta": 1}, 23500, 24500),
    (3, "Promo 3", {"Muzzarella": 1, "Calabresa": 1}, 16500, 17500),
    (4, "Promo 4", {"Panceta": 1, "Roquefort": 1, "Napolitana": 1}, 27000, 28000),
    (5, "Promo 5", {"Especial": 1, "Verdeo": 1, "Espinaca": 1, "4 quesos": 1}, 34500, 36000),
    (6, "Promo 6", {"Muzzarella": 5, "Especial": 5}, 80000, 82000),
    (7, "Promo 7", {"Muzzarella": 1, EMPANADAS: 6}, 19500, 20500),
    (8, "Promo 8", {"Muzzarella": 1, "Especial": 1, EMPANADAS: 12}, 40000, 42000),
    (9, "Docena", {EMPANADAS: 12}, 25000, None),  # por transferencia no hay docena
]


def promos(efectivo: bool = True) -> list[PromoDisponible]:
    """Las promos de la carta con el precio del medio de pago (como lo haría la app)."""
    disponibles = []
    for id_, nombre, componentes, precio_efectivo, precio_transferencia in CARTA:
        precio = precio_efectivo if efectivo else precio_transferencia
        if precio is not None:  # la docena no tiene precio por transferencia
            disponibles.append(PromoDisponible(id_, nombre, componentes, precio))
    return disponibles


def pedido(
    pizzas: dict[str, int], empanadas: int = 0, efectivo: bool = True
) -> dict[Clave, list[int]]:
    """Arma el pedido: para cada clave, el precio de cada unidad."""
    precios = PRECIOS_EFECTIVO if efectivo else PRECIOS_TRANSFERENCIA
    armado: dict[Clave, list[int]] = {
        nombre: [precios[nombre]] * cantidad for nombre, cantidad in pizzas.items()
    }
    if empanadas:
        armado[EMPANADAS] = [EMPANADA] * empanadas
    return armado


def usadas(aplicadas: tuple[PromoAplicada, ...]) -> Counter[str]:
    """Qué promos se usaron y cuántas veces: {"Promo 1": 1, ...}."""
    return Counter({promo.nombre: promo.veces for promo in aplicadas})


# --- Casos simples ---


def test_sin_nada_que_combine_no_hay_descuento() -> None:
    resultado = mejor_combinacion(pedido({"Muzzarella": 1, "Fugazzeta": 1}), promos())

    assert resultado.descuento == 0
    assert resultado.aplicadas == ()


def test_una_promo_exacta() -> None:
    resultado = mejor_combinacion(pedido({"Muzzarella": 2, "Especial": 1}), promos())

    assert resultado.descuento == 2500  # 25000 sueltas -> 22500
    (aplicada,) = resultado.aplicadas
    assert (aplicada.nombre, aplicada.veces, aplicada.ahorro) == ("Promo 1", 1, 2500)


def test_con_transferencia_se_usa_el_precio_de_transferencia() -> None:
    resultado = mejor_combinacion(
        pedido({"Muzzarella": 2, "Especial": 1}, efectivo=False), promos(efectivo=False)
    )

    assert resultado.descuento == 3000  # 26500 sueltas -> 23500


def test_sin_promos_no_hay_descuento() -> None:
    assert mejor_combinacion(pedido({"Muzzarella": 2, "Especial": 1}), []).descuento == 0


def test_una_promo_que_no_conviene_no_se_aplica() -> None:
    cara = [PromoDisponible(1, "Cara", {"Muzzarella": 1}, 99999)]

    assert mejor_combinacion(pedido({"Muzzarella": 1}), cara).descuento == 0


# --- Los ejemplos que confirmaste ---


def test_elige_la_combinacion_mas_barata() -> None:
    # Promo 1 + Muzzarella + Fugazzeta sueltas = 39000 (mejor que Promo 2 + 2 Muzza = 39500)
    resultado = mejor_combinacion(
        pedido({"Muzzarella": 3, "Especial": 1, "Fugazzeta": 1}), promos()
    )

    assert resultado.descuento == 41500 - 39000
    assert usadas(resultado.aplicadas) == {"Promo 1": 1}


def test_promo_7_y_docena_juntas() -> None:
    # Promo 7 + Docena = 44500 (sueltas: 8000 + 18 x 2200 = 47600)
    resultado = mejor_combinacion(pedido({"Muzzarella": 1}, empanadas=18), promos())

    assert resultado.descuento == 47600 - 44500
    assert usadas(resultado.aplicadas) == {"Promo 7": 1, "Docena": 1}


def test_promo_8_le_gana_a_la_docena() -> None:
    # Promo 8 = 40000 (dos pizzas sueltas + Docena = 42000)
    resultado = mejor_combinacion(pedido({"Muzzarella": 1, "Especial": 1}, empanadas=12), promos())

    assert resultado.descuento == 43400 - 40000
    assert usadas(resultado.aplicadas) == {"Promo 8": 1}


# --- Casos más finos ---


def test_no_se_queda_con_la_promo_que_mas_ahorra_de_a_una() -> None:
    # La promo 6 ahorra 5000 de una vez, pero 5 veces la promo 1 ahorra 12500.
    resultado = mejor_combinacion(pedido({"Muzzarella": 10, "Especial": 10}), promos())

    assert resultado.descuento == 12500
    assert usadas(resultado.aplicadas) == {"Promo 1": 5}


def test_la_misma_promo_varias_veces() -> None:
    resultado = mejor_combinacion(pedido({"Muzzarella": 4, "Especial": 2}), promos())

    (aplicada,) = resultado.aplicadas
    assert (aplicada.nombre, aplicada.veces, aplicada.ahorro) == ("Promo 1", 2, 5000)


def test_por_transferencia_no_hay_docena() -> None:
    # Promo 7 por transferencia: 20500 (sueltas: 8500 + 6 x 2200 = 21700). La docena no está.
    resultado = mejor_combinacion(
        pedido({"Muzzarella": 1}, empanadas=12, efectivo=False), promos(efectivo=False)
    )

    assert resultado.descuento == 1200
    assert usadas(resultado.aplicadas) == {"Promo 7": 1}


def test_a_la_promo_entran_primero_las_empanadas_mas_caras() -> None:
    # 7 comunes: 6 a $2200 y 1 a $2400 (si alguna vez tuvieran precios distintos).
    armado = pedido({"Muzzarella": 1})
    armado[EMPANADAS] = [2200] * 6 + [2400]

    resultado = mejor_combinacion(armado, promos())

    # A la promo 7 entran la de $2400 y 5 de $2200: 8000 + 2400 + 11000 = 21400 -> 19500
    assert resultado.descuento == 1900


def test_promos_de_cuatro_pizzas_distintas() -> None:
    resultado = mejor_combinacion(
        pedido({"Especial": 1, "Verdeo": 1, "Espinaca": 1, "4 quesos": 1}), promos()
    )

    assert resultado.descuento == 37000 - 34500
    assert usadas(resultado.aplicadas) == {"Promo 5": 1}


def test_un_pedido_grande_se_calcula_rapido() -> None:
    # 30 Muzzarella, 30 Especial y 60 empanadas: muchas combinaciones posibles.
    resultado = mejor_combinacion(
        pedido({"Muzzarella": 30, "Especial": 30}, empanadas=60), promos()
    )

    assert resultado.descuento > 0
