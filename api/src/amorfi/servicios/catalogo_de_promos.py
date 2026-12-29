"""Casos de uso de las promos guardadas: cargarlas, listarlas, crearlas y cambiarlas.

El cálculo de la mejor combinación está aparte, en promos.py (es una función pura).
"""

from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy.exc import IntegrityError

from amorfi.modelos import Categoria, ComponenteDePromo, Promo
from amorfi.repositorios import productos, promos, transaccion
from amorfi.servicios.productos import controlar_precios

# En una promo, estas categorías van siempre "a gusto" (ej.: 6 empanadas comunes) y las
# demás (pizzas y "otro"), siempre con el producto puntual (ej.: 2 Muzzarella). No se
# mezclan las dos formas en una categoría: el cálculo cuenta sus productos todos juntos o
# cada uno por separado, y mezclarlas haría que otras promos dejen de detectarse.
CATEGORIAS_A_GUSTO = frozenset(
    {Categoria.EMPANADA_COMUN, Categoria.EMPANADA_ESPECIAL, Categoria.FATAY, Categoria.POSTRE}
)

# Con una sola unidad no es una promo: para eso se cambia el precio del producto.
MINIMO_DE_UNIDADES = 2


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


@dataclass(frozen=True)
class ComponenteNuevo:
    """Algo que lleva una promo nueva: un producto (por su id) o una categoría a gusto."""

    cantidad: int
    producto_id: int | None = None
    categoria: Categoria | None = None


class PromoRepetida(Exception):
    def __init__(self, nombre: str) -> None:
        super().__init__(f"Ya existe una promo llamada '{nombre}'.")


class ComponenteInvalido(Exception):
    """Lo que lleva la promo no se puede usar; el mensaje dice por qué."""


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


def armar_componentes(nuevos: Sequence[ComponenteNuevo]) -> list[ComponenteDePromo]:
    """Controla lo que lleva una promo nueva y lo arma, en el mismo orden.

    Si algo viene repetido, se suma. Lanza ComponenteInvalido si algo no se puede usar.
    """
    cantidades: dict[int | Categoria, int] = {}
    for nuevo in nuevos:
        clave = nuevo.producto_id if nuevo.producto_id is not None else nuevo.categoria
        if clave is None or (nuevo.producto_id is not None and nuevo.categoria is not None):
            raise ComponenteInvalido("Cada cosa de la promo es un producto o una categoría.")
        if nuevo.cantidad < 1:
            raise ComponenteInvalido("Las cantidades tienen que ser mayores que cero.")
        cantidades[clave] = cantidades.get(clave, 0) + nuevo.cantidad

    if sum(cantidades.values()) < MINIMO_DE_UNIDADES:
        raise ComponenteInvalido(f"La promo tiene que llevar al menos {MINIMO_DE_UNIDADES} cosas.")

    encontrados = productos.buscar_varios_por_id(
        {clave for clave in cantidades if isinstance(clave, int)}
    )
    componentes = []
    for clave, cantidad in cantidades.items():
        if isinstance(clave, Categoria):
            if clave not in CATEGORIAS_A_GUSTO:
                raise ComponenteInvalido("Las pizzas y los otros productos se eligen de a uno.")
            componentes.append(ComponenteDePromo(categoria=clave, cantidad=cantidad))
            continue
        producto = encontrados.get(clave)
        if producto is None or not producto.activo:
            raise ComponenteInvalido("La promo lleva un producto que no existe o está desactivado.")
        if producto.categoria in CATEGORIAS_A_GUSTO:
            raise ComponenteInvalido(
                f"'{producto.nombre}' no se puede elegir solo: empanadas, fatay y postres "
                "van por cantidad, a gusto."
            )
        componentes.append(ComponenteDePromo(producto_id=clave, cantidad=cantidad))
    return componentes


def crear_promo(
    nombre: str,
    precio_efectivo: int,
    precio_transferencia: int | None,
    componentes: Sequence[ComponenteNuevo],
) -> Promo:
    """Crea una promo activa: desde ese momento se detecta sola en las ventas.

    precio_transferencia=None: vale solo en efectivo. Lanza PrecioInvalido, PromoRepetida
    (sin distinguir mayúsculas; cuentan también las desactivadas) o ComponenteInvalido.
    """
    controlar_precios(precio_efectivo, precio_transferencia)
    nombre = nombre.strip()
    if promos.buscar_por_nombre(nombre) is not None:
        raise PromoRepetida(nombre)

    promo = Promo(
        nombre=nombre,
        precio_efectivo=precio_efectivo,
        precio_transferencia=precio_transferencia,
        componentes=armar_componentes(componentes),
    )
    try:
        promos.agregar(promo)
    except IntegrityError:
        # Si dos personas crean la misma promo a la vez, frena la regla de la base.
        transaccion.deshacer()
        raise PromoRepetida(nombre) from None

    transaccion.confirmar()
    return promo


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
