"""Acceso a las tablas de pedidos por cobrar. La única parte de la app que las lee o las escribe."""

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from amorfi.extensiones import db
from amorfi.modelos import Pedido


def agregar(pedido: Pedido) -> Pedido:
    """Agrega un pedido nuevo (con sus ítems) y lo envía a la base (sin confirmar)."""
    db.session.add(pedido)
    db.session.flush()
    return pedido


def buscar_por_id(id_pedido: int, bloquear: bool = False) -> Pedido | None:
    """El pedido con sus ítems.

    Con bloquear=True lo deja bloqueado hasta confirmar o deshacer (SELECT ... FOR UPDATE):
    así dos personas no pueden cobrarlo (o editarlo y cancelarlo) a la vez.
    """
    consulta = select(Pedido).where(Pedido.id == id_pedido).options(selectinload(Pedido.items))
    if bloquear:
        consulta = consulta.with_for_update()
    return db.session.scalars(consulta).one_or_none()


def listar_pendientes() -> list[Pedido]:
    """Los pedidos sin cobrar ni cancelar, del más viejo al más nuevo (con sus ítems)."""
    consulta = (
        select(Pedido)
        .where(Pedido.cobrado_en.is_(None), Pedido.cancelado_en.is_(None))
        .order_by(Pedido.creado_en, Pedido.id)
        .options(selectinload(Pedido.items))
    )
    return list(db.session.scalars(consulta))


def guardar_cambios() -> None:
    """Envía a la base los cambios de un pedido ya guardado (sin confirmar)."""
    db.session.flush()
