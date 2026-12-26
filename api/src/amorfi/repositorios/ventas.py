"""Acceso a las tablas de ventas. La única parte de la app que las lee o las escribe."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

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


def totales_por_caja(ids_de_cajas: set[int]) -> dict[int, TotalesDeVentas]:
    """Para cada caja: cuántas ventas hubo y cuánto se cobró en cada medio (sin las
    anuladas). Una sola consulta para todas. Una caja sin ventas no aparece."""
    consulta = (
        select(
            Venta.caja_id,
            func.count(Venta.id),
            func.sum(Venta.pagado_efectivo),
            func.sum(Venta.pagado_transferencia),
        )
        .where(Venta.caja_id.in_(ids_de_cajas), Venta.anulada_en.is_(None))
        .group_by(Venta.caja_id)
    )
    return {
        caja_id: TotalesDeVentas(int(cantidad), int(efectivo), int(transferencia))
        for caja_id, cantidad, efectivo, transferencia in db.session.execute(consulta)
    }


def listar(
    desde: datetime | None,
    hasta: datetime | None,
    caja_id: int | None,
    incluir_anuladas: bool,
    salteo: int,
    limite: int,
) -> tuple[list[Venta], int]:
    """Una página de ventas, de la más nueva a la más vieja, y cuántas hay en total.

    desde incluido, hasta excluido. Trae los ítems y las promos de todas juntas (sin una
    consulta por venta).
    """
    condiciones = []
    if desde is not None:
        condiciones.append(Venta.creada_en >= desde)
    if hasta is not None:
        condiciones.append(Venta.creada_en < hasta)
    if caja_id is not None:
        condiciones.append(Venta.caja_id == caja_id)
    if not incluir_anuladas:
        condiciones.append(Venta.anulada_en.is_(None))

    total = db.session.scalar(select(func.count(Venta.id)).where(*condiciones)) or 0
    consulta = (
        select(Venta)
        .where(*condiciones)
        .order_by(Venta.creada_en.desc(), Venta.id.desc())
        .offset(salteo)
        .limit(limite)
        .options(selectinload(Venta.items), selectinload(Venta.promos_aplicadas))
    )
    return list(db.session.scalars(consulta)), total
