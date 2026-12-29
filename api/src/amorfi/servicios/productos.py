"""Casos de uso del catálogo: listar, crear y modificar productos, y cargar la carta."""

from collections.abc import Iterable
from dataclasses import dataclass

from sqlalchemy.exc import IntegrityError

from amorfi.modelos import Categoria, Producto
from amorfi.repositorios import productos, transaccion

# Solo entre estas se puede cambiar la categoría de un producto: todas llevan stock. Las
# pizzas (que se venden a la piedra o al molde) y "otro" no llevan, así que quedan fijas.
CATEGORIAS_INTERCAMBIABLES = frozenset(
    {Categoria.EMPANADA_COMUN, Categoria.EMPANADA_ESPECIAL, Categoria.FATAY, Categoria.POSTRE}
)


class PrecioInvalido(Exception):
    """Un precio no es mayor que cero."""

    def __init__(self) -> None:
        super().__init__("Los precios tienen que ser mayores que cero.")


class ProductoNoEncontrado(Exception):
    """No hay ningún producto con ese id."""

    def __init__(self) -> None:
        super().__init__("No existe ese producto.")


class ProductoRepetido(Exception):
    """Ya hay un producto con ese nombre en esa categoría."""

    def __init__(self, nombre: str) -> None:
        super().__init__(f"Ya existe un producto llamado '{nombre}' en esa categoría.")
        self.nombre = nombre


class CambioDeCategoriaInvalido(Exception):
    """El producto es, o pasaría a ser, de una categoría que no se puede cambiar."""

    def __init__(self) -> None:
        super().__init__("Solo se puede cambiar la categoría entre empanadas, fatay y postres.")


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
    controlar_precios(datos.precio_efectivo, datos.precio_transferencia)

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


def controlar_precios(*precios: int | None) -> None:
    """Lanza PrecioInvalido si alguno de los precios indicados no es mayor que cero."""
    if any(precio is not None and precio <= 0 for precio in precios):
        raise PrecioInvalido()


def controlar_cambio_de_categoria(actual: Categoria, nueva: Categoria) -> None:
    """Lanza CambioDeCategoriaInvalido si no se puede pasar de una categoría a la otra."""
    if nueva is not actual and not {actual, nueva} <= CATEGORIAS_INTERCAMBIABLES:
        raise CambioDeCategoriaInvalido()


def modificar_producto(
    id_producto: int,
    nombre: str | None = None,
    descripcion: str | None = None,
    categoria: Categoria | None = None,
    precio_efectivo: int | None = None,
    precio_transferencia: int | None = None,
    activo: bool | None = None,
) -> Producto:
    """Cambia los datos de un producto. None = no cambiar.

    Para borrar la descripción se manda un texto vacío. La categoría se cambia solo entre
    empanadas, fatay y postres; de ella depende en qué promos entra. El precio no cambia
    solo con la categoría: se manda aparte.
    Cambiar un precio no afecta las ventas ya hechas: cada venta guarda lo que cobró.
    """
    controlar_precios(precio_efectivo, precio_transferencia)

    producto = productos.buscar_por_id(id_producto)
    if producto is None:
        raise ProductoNoEncontrado()

    if nombre is not None or categoria is not None:
        nombre_final = producto.nombre if nombre is None else nombre.strip()
        categoria_final = producto.categoria if categoria is None else categoria
        controlar_cambio_de_categoria(producto.categoria, categoria_final)
        otro = productos.buscar_por_nombre(categoria_final, nombre_final)
        if otro is not None and otro.id != producto.id:
            raise ProductoRepetido(nombre_final)
        producto.nombre = nombre_final
        producto.categoria = categoria_final
    if descripcion is not None:
        producto.descripcion = descripcion.strip() or None
    if precio_efectivo is not None:
        producto.precio_efectivo = precio_efectivo
    if precio_transferencia is not None:
        producto.precio_transferencia = precio_transferencia
    if activo is not None:
        producto.activo = activo

    try:
        transaccion.confirmar()
    except IntegrityError:
        # Otro producto tomó ese nombre al mismo tiempo: lo frena la regla de la base.
        transaccion.deshacer()
        raise ProductoRepetido(producto.nombre) from None
    return producto


def cambiar_precios_de_categoria(
    categoria: Categoria, precio_efectivo: int, precio_transferencia: int
) -> int:
    """Pone el mismo precio a todos los productos activos de una categoría.

    Los inactivos no se tocan (si se reactivan, se les pone el precio a mano).
    Devuelve cuántos productos cambió.
    """
    controlar_precios(precio_efectivo, precio_transferencia)

    lista = productos.listar_activos_de_categoria(categoria)
    for producto in lista:
        producto.precio_efectivo = precio_efectivo
        producto.precio_transferencia = precio_transferencia

    transaccion.confirmar()
    return len(lista)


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
