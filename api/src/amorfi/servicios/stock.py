"""Casos de uso del stock: cargar la producción, consultar cuánto hay, y descontar o
devolver lo de las ventas (esto último lo usa el servicio de ventas).

El stock no se guarda como un número: es la suma de los movimientos de cada producto
(la producción suma, las ventas restan y sus anulaciones devuelven).
"""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from amorfi.modelos import (
    Categoria,
    ItemDeVenta,
    MovimientoDeStock,
    Producto,
    TipoDeItem,
    TipoDeMovimiento,
)
from amorfi.repositorios import movimientos_de_stock, productos, transaccion
from amorfi.servicios.precios import ErrorDeVenta
from amorfi.servicios.productos import ProductoNoEncontrado

# Solo estas categorías llevan stock. Las pizzas, "otro" y los ítems libres, no.
CATEGORIAS_CON_STOCK = frozenset(
    {Categoria.EMPANADA_COMUN, Categoria.EMPANADA_ESPECIAL, Categoria.FATAY, Categoria.POSTRE}
)


class ProductoSinStock(Exception):
    """El producto es de una categoría que no lleva stock (ej.: una pizza)."""

    def __init__(self, nombre: str) -> None:
        super().__init__(f"'{nombre}' no lleva stock.")
        self.nombre = nombre


class ProductoDesactivado(Exception):
    def __init__(self, nombre: str) -> None:
        super().__init__(f"'{nombre}' está desactivado.")
        self.nombre = nombre


class CantidadInvalida(Exception):
    def __init__(self) -> None:
        super().__init__("Las cantidades tienen que ser mayores que cero.")


class ProduccionVacia(Exception):
    def __init__(self) -> None:
        super().__init__("La producción tiene que tener al menos un producto.")


@dataclass(frozen=True)
class Faltante:
    """Un producto del que no alcanza el stock para una venta."""

    producto_id: int
    nombre: str
    pedido: int
    disponible: int


class StockInsuficiente(ErrorDeVenta):
    codigo = "stock_insuficiente"

    def __init__(self, faltantes: Sequence[Faltante]) -> None:
        detalle = "; ".join(
            f"{f.nombre} (se piden {f.pedido}, hay {f.disponible})" for f in faltantes
        )
        super().__init__(f"No hay stock suficiente: {detalle}.")
        self.faltantes = list(faltantes)

    def extra(self) -> dict[str, object]:
        return {
            "faltantes": [
                {
                    "producto_id": f.producto_id,
                    "nombre": f.nombre,
                    "pedido": f.pedido,
                    "disponible": f.disponible,
                }
                for f in self.faltantes
            ]
        }


@dataclass(frozen=True)
class ItemDeProduccion:
    """Cuántas unidades de un producto se cocinaron."""

    producto_id: int
    cantidad: int


@dataclass(frozen=True)
class StockDeProducto:
    producto: Producto
    cantidad: int


def lleva_stock(producto: Producto) -> bool:
    return producto.categoria in CATEGORIAS_CON_STOCK


def cargar_produccion(
    items: Sequence[ItemDeProduccion], usuario_id: int
) -> list[MovimientoDeStock]:
    """Suma al stock lo que se cocinó.

    Controla toda la lista antes de guardar: si algo está mal, no se guarda nada.
    """
    if not items:
        raise ProduccionVacia()
    if any(item.cantidad < 1 for item in items):
        raise CantidadInvalida()

    encontrados = productos.buscar_varios_por_id({item.producto_id for item in items})
    for item in items:
        producto = encontrados.get(item.producto_id)
        if producto is None:
            raise ProductoNoEncontrado()
        if not lleva_stock(producto):
            raise ProductoSinStock(producto.nombre)
        if not producto.activo:
            raise ProductoDesactivado(producto.nombre)

    movimientos = [
        MovimientoDeStock(
            producto_id=item.producto_id,
            tipo=TipoDeMovimiento.PRODUCCION,
            cantidad=item.cantidad,
            usuario_id=usuario_id,
        )
        for item in items
    ]
    movimientos_de_stock.agregar_varios(movimientos)
    transaccion.confirmar()
    return movimientos


def consultar_stock() -> list[StockDeProducto]:
    """Cuánto hay de cada producto activo que lleva stock (0 si nunca se cocinó).

    Ordenados por categoría y nombre, como el catálogo.
    """
    con_stock = [p for p in productos.listar(solo_activos=True) if lleva_stock(p)]
    stock = movimientos_de_stock.stock_por_producto({p.id for p in con_stock})
    return [StockDeProducto(p, stock.get(p.id, 0)) for p in con_stock]


# --- Ventas y anulaciones (las usa el servicio de ventas; no confirman: lo hace él) ---


def unidades_que_llevan_stock(
    items: Iterable[ItemDeVenta], productos_de_la_venta: dict[int, Producto]
) -> dict[int, int]:
    """Cuántas unidades de cada producto con stock lleva la venta: {id: unidades}.

    Un mismo producto puede venir en varios ítems: se suma. El miti miti (solo pizzas)
    y los ítems libres no llevan stock.
    """
    unidades: dict[int, int] = {}
    for item in items:
        if item.tipo is not TipoDeItem.PRODUCTO or item.producto_id is None:
            continue
        if lleva_stock(productos_de_la_venta[item.producto_id]):
            unidades[item.producto_id] = unidades.get(item.producto_id, 0) + item.cantidad
    return unidades


def reservar(unidades: dict[int, int], productos_de_la_venta: dict[int, Producto]) -> None:
    """Bloquea los productos y controla que alcance el stock.

    El bloqueo dura hasta que la venta se guarda (o se descarta): si otra venta de los
    mismos productos llega a la vez, espera y después controla con el stock ya
    descontado. Así nunca se vende lo que no hay. Lanza StockInsuficiente.
    """
    if not unidades:
        return
    productos.bloquear(set(unidades))
    stock = movimientos_de_stock.stock_por_producto(set(unidades))

    faltantes = [
        Faltante(producto_id, productos_de_la_venta[producto_id].nombre, pedido, disponible)
        for producto_id, pedido in sorted(unidades.items())
        if pedido > (disponible := stock.get(producto_id, 0))
    ]
    if faltantes:
        raise StockInsuficiente(faltantes)


def descontar_venta(venta_id: int, unidades: dict[int, int], usuario_id: int) -> None:
    """Un movimiento de venta (que resta) por cada producto con stock."""
    movimientos_de_stock.agregar_varios(
        MovimientoDeStock(
            producto_id=producto_id,
            tipo=TipoDeMovimiento.VENTA,
            cantidad=-cantidad,
            venta_id=venta_id,
            usuario_id=usuario_id,
        )
        for producto_id, cantidad in sorted(unidades.items())
    )


def devolver_venta(venta_id: int, usuario_id: int) -> None:
    """Devuelve al stock lo que descontó una venta (al anularla)."""
    movimientos_de_stock.agregar_varios(
        MovimientoDeStock(
            producto_id=salida.producto_id,
            tipo=TipoDeMovimiento.ANULACION,
            cantidad=-salida.cantidad,
            venta_id=venta_id,
            usuario_id=usuario_id,
        )
        for salida in movimientos_de_stock.de_la_venta(venta_id, TipoDeMovimiento.VENTA)
    )
