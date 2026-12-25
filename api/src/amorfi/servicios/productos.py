"""Casos de uso del catálogo: listar y crear productos, y cargar la carta."""

from collections.abc import Iterable
from dataclasses import dataclass

from sqlalchemy.exc import IntegrityError

from amorfi.modelos import Categoria, Producto
from amorfi.repositorios import productos, transaccion


class PrecioInvalido(Exception):
    """Un precio no es mayor que cero."""

    def __init__(self) -> None:
        super().__init__("Los precios tienen que ser mayores que cero.")


class ProductoRepetido(Exception):
    """Ya hay un producto con ese nombre en esa categoría."""

    def __init__(self, nombre: str) -> None:
        super().__init__(f"Ya existe un producto llamado '{nombre}' en esa categoría.")
        self.nombre = nombre


@dataclass(frozen=True)
class DatosDeProducto:
    """Lo necesario para crear un producto."""

    nombre: str
    categoria: Categoria
    precio_efectivo: int
    precio_transferencia: int
    descripcion: str | None = None


def listar_productos(solo_activos: bool) -> list[Producto]:
    """Los productos ordenados por categoría y nombre: todos, o solo los activos."""
    return productos.listar(solo_activos)


def crear_producto(datos: DatosDeProducto) -> Producto:
    """Crea un producto y lo guarda.

    Lanza PrecioInvalido si algún precio no es mayor que cero, y ProductoRepetido si ya
    hay uno con ese nombre en la categoría (sin distinguir mayúsculas).
    """
    if datos.precio_efectivo <= 0 or datos.precio_transferencia <= 0:
        raise PrecioInvalido()

    nombre = datos.nombre.strip()
    if productos.buscar_por_nombre(datos.categoria, nombre) is not None:
        raise ProductoRepetido(nombre)

    producto = Producto(
        nombre=nombre,
        categoria=datos.categoria,
        precio_efectivo=datos.precio_efectivo,
        precio_transferencia=datos.precio_transferencia,
        # Una descripción vacía o de puros espacios se guarda como "sin descripción".
        descripcion=(datos.descripcion or "").strip() or None,
    )
    try:
        productos.agregar(producto)
    except IntegrityError:
        # Si dos personas crean el mismo producto a la vez, frena la regla de la base.
        transaccion.deshacer()
        raise ProductoRepetido(nombre) from None

    transaccion.confirmar()
    return producto


def cargar_carta(carta: Iterable[DatosDeProducto]) -> tuple[int, int]:
    """Crea los productos de la carta que todavía no existen.

    Los que ya existen se saltean (no se les cambia el precio), así que se puede
    correr más de una vez sin duplicar nada. Devuelve (creados, salteados).
    """
    creados = salteados = 0
    for datos in carta:
        try:
            crear_producto(datos)
            creados += 1
        except ProductoRepetido:
            salteados += 1
    return creados, salteados
