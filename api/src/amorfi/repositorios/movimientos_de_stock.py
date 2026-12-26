"""Acceso a la tabla de movimientos de stock. La única parte de la app que la lee o la escribe."""

from collections.abc import Iterable

from sqlalchemy import func, select

from amorfi.extensiones import db
from amorfi.modelos import MovimientoDeStock, TipoDeMovimiento


def agregar_varios(movimientos: Iterable[MovimientoDeStock]) -> None:
    """Agrega movimientos nuevos y los envía a la base (sin confirmar)."""
    db.session.add_all(movimientos)
    db.session.flush()


def stock_por_producto(ids: set[int] | None = None) -> dict[int, int]:
    """El stock de cada producto (la suma de sus movimientos), en una sola consulta.

    Con ids, solo de esos productos. Un producto sin movimientos no aparece (tiene 0).
    """
    consulta = select(MovimientoDeStock.producto_id, func.sum(MovimientoDeStock.cantidad)).group_by(
        MovimientoDeStock.producto_id
    )
    if ids is not None:
        consulta = consulta.where(MovimientoDeStock.producto_id.in_(ids))
    return {producto_id: int(total) for producto_id, total in db.session.execute(consulta)}


def de_la_venta(venta_id: int, tipo: TipoDeMovimiento) -> list[MovimientoDeStock]:
    """Los movimientos de ese tipo que generó una venta."""
    consulta = (
        select(MovimientoDeStock)
        .where(MovimientoDeStock.venta_id == venta_id, MovimientoDeStock.tipo == tipo)
        .order_by(MovimientoDeStock.id)
    )
    return list(db.session.scalars(consulta))
