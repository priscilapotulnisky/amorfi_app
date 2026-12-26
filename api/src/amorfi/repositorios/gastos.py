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


def totales_por_medio(caja_id: int) -> dict[MedioDePago, int]:
    """Cuánto se gastó en cada medio en esa caja, sin los gastos anulados."""
    consulta = (
        select(Gasto.medio, func.sum(Gasto.monto))
        .where(Gasto.caja_id == caja_id, Gasto.anulado_en.is_(None))
        .group_by(Gasto.medio)
    )
    return {medio: int(total) for medio, total in db.session.execute(consulta)}
