"""El cálculo de la combinación de promos más barata para el cliente.

Es una función pura: recibe lo que se pidió y las promos disponibles (ya con el precio
del medio de pago que corresponde) y devuelve cuánto se descuenta y con qué promos.
No sabe nada de la base de datos ni de la carta: sirve para cualquier lista de promos.

Cómo se representa un pedido: cada "clave" es algo que una promo puede pedir.
- El id de un producto (ej.: la Muzzarella), para las pizzas.
- El nombre de una categoría (ej.: "empanada_comun"), cuando la promo acepta cualquier
  producto de esa categoría: las empanadas comunes cuentan todas juntas porque en las
  promos se pueden mezclar gustos.
Para cada clave se indica el precio de cada unidad pedida.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import cache
from itertools import accumulate

# La clave del grupo de empanadas comunes (el valor de su categoría).
GRUPO_EMPANADAS_COMUNES = "empanada_comun"

type Clave = int | str


@dataclass(frozen=True)
class PromoDisponible:
    """Una promo que se puede aplicar, con el precio del medio de pago de la venta."""

    id: int
    nombre: str
    componentes: Mapping[Clave, int]  # qué lleva: clave -> cantidad
    precio: int


@dataclass(frozen=True)
class PromoUsada:
    """Una promo que entró en la venta: cuántas veces y cuánto se ahorró en total."""

    id: int
    nombre: str
    veces: int
    ahorro: int


@dataclass(frozen=True)
class ResultadoDePromos:
    descuento: int
    aplicadas: tuple[PromoUsada, ...]


SIN_PROMOS = ResultadoDePromos(descuento=0, aplicadas=())


def mejor_combinacion(
    pedido: Mapping[Clave, Sequence[int]], promos: Sequence[PromoDisponible]
) -> ResultadoDePromos:
    """La combinación de promos que deja el total más bajo.

    Prueba todas las combinaciones posibles (no se queda con la primera que encuentra):
    por ejemplo, con 10 Muzzarella y 10 Especial conviene aplicar 5 veces la promo 1
    y no 2 veces la promo 6, aunque la 6 sea la que más ahorra de a una.

    Si una clave tiene unidades con precios distintos (ej.: una empanada común con otro
    precio), a la promo entran primero las más caras: es lo que más ahorra.
    """
    # Solo importan las claves que alguna promo pide.
    claves = sorted({clave for promo in promos for clave in promo.componentes}, key=str)
    if not claves:
        return SIN_PROMOS

    # Para cada clave: los precios de mayor a menor, acumulados. acumulados[k] es lo que
    # valen sueltas las k unidades más caras (acumulados[0] = 0).
    acumulados = [[0, *accumulate(sorted(pedido.get(clave, []), reverse=True))] for clave in claves]
    disponibles = tuple(len(precios) - 1 for precios in acumulados)
    # Cada promo como una tupla de cantidades, en el mismo orden que las claves.
    pedidos_por_promo = [
        tuple(promo.componentes.get(clave, 0) for clave in claves) for promo in promos
    ]

    @cache
    def mejor_desde(usadas: tuple[int, ...]) -> tuple[int, tuple[tuple[int, int], ...]]:
        """El mayor ahorro posible con lo que queda sin usar.

        "usadas" dice cuántas unidades de cada clave ya entraron en alguna promo.
        Devuelve (ahorro, ((índice de promo, ahorro de esa vez), ...)).
        Guardar los resultados (cache) evita recalcular lo mismo una y otra vez.
        """
        mejor: tuple[int, tuple[tuple[int, int], ...]] = (0, ())  # no aplicar ninguna más
        for indice, cantidades in enumerate(pedidos_por_promo):
            nuevas = tuple(u + c for u, c in zip(usadas, cantidades, strict=True))
            if any(n > d for n, d in zip(nuevas, disponibles, strict=True)):
                continue  # no alcanza lo pedido para esta promo
            valor_suelto = sum(
                precios[n] - precios[u]
                for precios, u, n in zip(acumulados, usadas, nuevas, strict=True)
            )
            ahorro_de_esta = valor_suelto - promos[indice].precio
            if ahorro_de_esta <= 0:
                continue  # esta promo no conviene
            ahorro_del_resto, aplicadas_del_resto = mejor_desde(nuevas)
            total = ahorro_de_esta + ahorro_del_resto
            if total > mejor[0]:
                mejor = (total, ((indice, ahorro_de_esta), *aplicadas_del_resto))
        return mejor

    descuento, aplicaciones = mejor_desde(tuple(0 for _ in claves))

    # Agrupa las aplicaciones por promo: cuántas veces y cuánto ahorró en total.
    veces: dict[int, int] = {}
    ahorros: dict[int, int] = {}
    for indice, ahorro in aplicaciones:
        veces[indice] = veces.get(indice, 0) + 1
        ahorros[indice] = ahorros.get(indice, 0) + ahorro
    aplicadas = tuple(
        PromoUsada(promos[i].id, promos[i].nombre, veces[i], ahorros[i]) for i in sorted(veces)
    )
    return ResultadoDePromos(descuento=descuento, aplicadas=aplicadas)
