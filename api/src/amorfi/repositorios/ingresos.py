"""Acceso a la tabla de ingresos de la caja. La única parte de la app que la lee o la escribe."""

from sqlalchemy import func, select

from amorfi.extensiones import db
from amorfi.modelos import Ingreso, MedioDePago


def buscar_por_id(id_ingreso: int) -> Ingreso | None:
    return db.session.get(Ingreso, id_ingreso)


def agregar(ingreso: Ingreso) -> Ingreso:
    """Agrega un ingreso nuevo y lo envía a la base (sin confirmar)."""
    db.session.add(ingreso)
    db.session.flush()
    return ingreso


def totales_por_caja(ids_de_cajas: set[int]) -> dict[int, dict[MedioDePago, int]]:
    """Para cada caja, cuánto entró en cada medio (sin los anulados). Una sola consulta."""
    consulta = (
        select(Ingreso.caja_id, Ingreso.medio, func.sum(Ingreso.monto))
        .where(Ingreso.caja_id.in_(ids_de_cajas), Ingreso.anulado_en.is_(None))
        .group_by(Ingreso.caja_id, Ingreso.medio)
    )
    totales: dict[int, dict[MedioDePago, int]] = {}
    for caja_id, medio, total in db.session.execute(consulta):
        totales.setdefault(caja_id, {})[medio] = int(total)
    return totales
