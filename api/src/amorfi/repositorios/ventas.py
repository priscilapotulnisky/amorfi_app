"""Acceso a las tablas de ventas. La única parte de la app que las lee o las escribe."""

from dataclasses import dataclass

from sqlalchemy import func, select

from amorfi.extensiones import db
from amorfi.modelos import Venta


@dataclass(frozen=True)
class TotalesDeVentas:
    cantidad: int
    efectivo: int  # lo cobrado en efectivo
    transferencia: int  # lo cobrado por transferencia


def buscar_por_id(id_venta: int) -> Venta | None:
    """La venta con ese id (con sus ítems), o None si no existe."""
    return db.session.get(Venta, id_venta)


def agregar(venta: Venta) -> Venta:
    """Agrega una venta nueva, con sus ítems, y la envía a la base (sin confirmar)."""
    db.session.add(venta)
    db.session.flush()
    return venta


def totales_de_caja(caja_id: int) -> TotalesDeVentas:
    """Cuántas ventas hubo en esa caja y cuánto se cobró en cada medio (sin las anuladas)."""
    consulta = select(
        func.count(Venta.id),
        func.coalesce(func.sum(Venta.pagado_efectivo), 0),
        func.coalesce(func.sum(Venta.pagado_transferencia), 0),
    ).where(Venta.caja_id == caja_id, Venta.anulada_en.is_(None))
    cantidad, efectivo, transferencia = db.session.execute(consulta).one()
    return TotalesDeVentas(int(cantidad), int(efectivo), int(transferencia))
