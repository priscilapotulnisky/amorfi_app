"""Acceso a la tabla de gastos. La única parte de la app que la lee o la escribe."""

from sqlalchemy import func, select

from amorfi.extensiones import db
from amorfi.modelos import Gasto, MedioDePago


def buscar_por_id(id_gasto: int) -> Gasto | None:
    return db.session.get(Gasto, id_gasto)


def agregar(gasto: Gasto) -> Gasto:
    """Agrega un gasto nuevo y lo envía a la base (sin confirmar)."""
    db.session.add(gasto)
    db.session.flush()
    return gasto


def totales_por_caja(ids_de_cajas: set[int]) -> dict[int, dict[MedioDePago, int]]:
    """Para cada caja, cuánto se gastó en cada medio (sin los anulados). Una sola consulta."""
    consulta = (
        select(Gasto.caja_id, Gasto.medio, func.sum(Gasto.monto))
        .where(Gasto.caja_id.in_(ids_de_cajas), Gasto.anulado_en.is_(None))
        .group_by(Gasto.caja_id, Gasto.medio)
    )
    totales: dict[int, dict[MedioDePago, int]] = {}
    for caja_id, medio, total in db.session.execute(consulta):
        totales.setdefault(caja_id, {})[medio] = int(total)
    return totales
