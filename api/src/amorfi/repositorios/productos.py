"""Acceso a la tabla de productos. La única parte de la app que la lee o la escribe."""

from sqlalchemy import func, select

from amorfi.extensiones import db
from amorfi.modelos import Categoria, Producto


def buscar_por_id(id_producto: int) -> Producto | None:
    """El producto con ese id, o None si no existe."""
    return db.session.get(Producto, id_producto)


def buscar_varios_por_id(ids: set[int]) -> dict[int, Producto]:
    """Los productos con esos ids, en una sola consulta: {id: producto}."""
    consulta = select(Producto).where(Producto.id.in_(ids))
    return {producto.id: producto for producto in db.session.scalars(consulta)}


def bloquear(ids: set[int]) -> None:
    """Bloquea esos productos hasta confirmar o deshacer (SELECT ... FOR UPDATE).

    Otra operación que quiera bloquearlos espera a que esta termine. Se bloquean siempre
    en el mismo orden (por id) para que dos operaciones no queden esperándose entre sí.
    """
    consulta = select(Producto.id).where(Producto.id.in_(ids)).order_by(Producto.id)
    db.session.execute(consulta.with_for_update())


def buscar_por_nombre(categoria: Categoria, nombre: str) -> Producto | None:
    """El producto con ese nombre en esa categoría, sin distinguir mayúsculas."""
    consulta = select(Producto).where(
        Producto.categoria == categoria, func.lower(Producto.nombre) == nombre.lower()
    )
    return db.session.scalars(consulta).one_or_none()


def listar(solo_activos: bool = False) -> list[Producto]:
    """Los productos ordenados por categoría y nombre: todos, o solo los activos."""
    consulta = select(Producto).order_by(Producto.categoria, Producto.nombre)
    if solo_activos:
        consulta = consulta.where(Producto.activo)
    return list(db.session.scalars(consulta))


def listar_activos_de_categoria(categoria: Categoria) -> list[Producto]:
    """Los productos activos de una categoría."""
    consulta = select(Producto).where(Producto.categoria == categoria, Producto.activo)
    return list(db.session.scalars(consulta))


def agregar(producto: Producto) -> Producto:
    """Agrega un producto nuevo y lo envía a la base (sin confirmar)."""
    db.session.add(producto)
    db.session.flush()
    return producto
