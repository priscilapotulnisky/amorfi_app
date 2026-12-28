"""Acceso a la tabla de cajas. La única parte de la app que la lee o la escribe."""

from sqlalchemy import func, select
from sqlalchemy.orm import selectinload

from amorfi.extensiones import db
from amorfi.modelos import Caja


def buscar_por_id(id_caja: int) -> Caja | None:
    return db.session.get(Caja, id_caja)


def buscar_abierta(bloquear: bool = False) -> Caja | None:
    """La caja abierta (hay una sola, o ninguna).

    Con bloquear=True la deja bloqueada hasta confirmar o deshacer (SELECT ... FOR UPDATE):
    así un gasto o una venta no pueden entrar justo mientras se cierra.
    """
    consulta = select(Caja).where(Caja.cerrada_en.is_(None))
    if bloquear:
        consulta = consulta.with_for_update()
    return db.session.scalars(consulta).one_or_none()


def agregar(caja: Caja) -> Caja:
    """Agrega una caja nueva y la envía a la base (sin confirmar)."""
    db.session.add(caja)
    db.session.flush()
    return caja


def listar(salteo: int, limite: int) -> tuple[list[Caja], int]:
    """Una página de cajas, de la más nueva a la más vieja (con sus gastos), y el total."""
    total = db.session.scalar(select(func.count(Caja.id))) or 0
    consulta = (
        select(Caja)
        .order_by(Caja.abierta_en.desc(), Caja.id.desc())
        .offset(salteo)
        .limit(limite)
        .options(selectinload(Caja.gastos), selectinload(Caja.ingresos))
    )
    return list(db.session.scalars(consulta)), total
