"""Casos de uso de las promos guardadas: cargarlas, listarlas y cambiarlas.

El cálculo de la mejor combinación está aparte, en promos.py (es una función pura).
"""

from collections.abc import Sequence
from dataclasses import dataclass

from amorfi.modelos import Categoria, ComponenteDePromo, Promo
from amorfi.repositorios import productos, promos, transaccion
from amorfi.servicios.productos import controlar_precios


@dataclass(frozen=True)
class DatosDeComponente:
    """Un producto puntual (por su nombre) o, si nombre_producto es None, cualquiera de
    la categoría (ej.: 6 empanadas comunes de cualquier gusto)."""

    categoria: Categoria
    cantidad: int
    nombre_producto: str | None = None


@dataclass(frozen=True)
class DatosDePromo:
    nombre: str
    precio_efectivo: int
    precio_transferencia: int | None
    componentes: Sequence[DatosDeComponente]


class PromoNoEncontrada(Exception):
    def __init__(self) -> None:
        super().__init__("No existe esa promo.")


class ProductoDeLaPromoNoEncontrado(Exception):
    def __init__(self, promo: str, producto: str) -> None:
        super().__init__(
            f"La promo '{promo}' lleva '{producto}', que no está en el catálogo. "
            "¿Corriste antes 'cargar-carta'?"
        )


def armar_componente(promo: str, datos: DatosDeComponente) -> ComponenteDePromo:
    if datos.nombre_producto is None:
        return ComponenteDePromo(categoria=datos.categoria, cantidad=datos.cantidad)

    producto = productos.buscar_por_nombre(datos.categoria, datos.nombre_producto)
    if producto is None:
        raise ProductoDeLaPromoNoEncontrado(promo, datos.nombre_producto)
    return ComponenteDePromo(producto_id=producto.id, cantidad=datos.cantidad)


def cargar_promos(datos: Sequence[DatosDePromo]) -> tuple[int, int]:
    """Crea las promos que todavía no existen. Devuelve (creadas, salteadas).

    Las que ya existen se saltean (no se les cambia el precio). Si a alguna le falta un
    producto en el catálogo, lanza ProductoDeLaPromoNoEncontrado y no carga ninguna.
    """
    nuevas: list[Promo] = []
    for promo in datos:
        if promos.buscar_por_nombre(promo.nombre) is not None:
            continue
        componentes = [armar_componente(promo.nombre, c) for c in promo.componentes]
        nuevas.append(
            Promo(
                nombre=promo.nombre,
                precio_efectivo=promo.precio_efectivo,
                precio_transferencia=promo.precio_transferencia,
                componentes=componentes,
            )
        )

    # Recién acá se guarda: si faltaba algún producto, ya se cortó arriba sin guardar nada.
    for promo_nueva in nuevas:
        promos.agregar(promo_nueva)
    transaccion.confirmar()
    return len(nuevas), len(datos) - len(nuevas)


# Cómo se nombra cada categoría cuando una promo acepta cualquier producto de ella.
NOMBRES_DE_CATEGORIA = {
    Categoria.PIZZA: "pizzas",
    Categoria.EMPANADA_COMUN: "empanadas comunes (cualquier gusto)",
    Categoria.EMPANADA_ESPECIAL: "empanadas especiales",
    Categoria.FATAY: "fatay",
    Categoria.POSTRE: "postres",
    Categoria.OTRO: "otros",
}


def describir(componente: ComponenteDePromo) -> str:
    """Ej.: "2 x Muzzarella" o "12 x empanadas comunes (cualquier gusto)"."""
    if componente.producto is not None:
        nombre = componente.producto.nombre
    elif componente.categoria is not None:
        nombre = NOMBRES_DE_CATEGORIA[componente.categoria]
    else:  # la base no lo permite (regla "producto_o_categoria")
        raise ValueError(f"El componente {componente.id} no tiene producto ni categoría.")
    return f"{componente.cantidad} x {nombre}"


def describir_promo(promo: Promo) -> str:
    """Ej.: "2 x Muzzarella + 1 x Especial"."""
    return " + ".join(describir(componente) for componente in promo.componentes)


def listar_promos(solo_activas: bool) -> list[Promo]:
    """Las promos ordenadas como en la carta: todas, o solo las activas."""
    return promos.listar(solo_activas)


class _SinCambio:
    """Marca "no se mandó este dato" (distinto de None, que en precio_transferencia
    significa "la promo no vale por transferencia")."""


SIN_CAMBIO = _SinCambio()


def modificar_promo(
    id_promo: int,
    precio_efectivo: int | None = None,
    precio_transferencia: int | None | _SinCambio = SIN_CAMBIO,
    activo: bool | None = None,
) -> Promo:
    """Cambia los precios o el estado de una promo.

    precio_transferencia=None deja la promo sin precio por transferencia (no vale por
    ese medio, como la docena). Lo que no se manda no cambia.
    Lo que lleva cada promo no se cambia acá: las ventas hechas guardan cuáles se usaron.
    """
    nuevo_transferencia = (
        None if isinstance(precio_transferencia, _SinCambio) else precio_transferencia
    )
    controlar_precios(precio_efectivo, nuevo_transferencia)

    promo = promos.buscar_por_id(id_promo)
    if promo is None:
        raise PromoNoEncontrada()

    if precio_efectivo is not None:
        promo.precio_efectivo = precio_efectivo
    if not isinstance(precio_transferencia, _SinCambio):
        promo.precio_transferencia = precio_transferencia
    if activo is not None:
        promo.activo = activo

    transaccion.confirmar()
    return promo
