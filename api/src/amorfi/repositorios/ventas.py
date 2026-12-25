"""Acceso a las tablas de ventas. La única parte de la app que las lee o las escribe."""

from amorfi.extensiones import db
from amorfi.modelos import Venta


def buscar_por_id(id_venta: int) -> Venta | None:
    """La venta con ese id (con sus ítems), o None si no existe."""
    return db.session.get(Venta, id_venta)


def agregar(venta: Venta) -> Venta:
    """Agrega una venta nueva, con sus ítems, y la envía a la base (sin confirmar)."""
    db.session.add(venta)
    db.session.flush()
    return venta
