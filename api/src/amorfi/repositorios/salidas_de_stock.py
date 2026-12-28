"""Acceso a la tabla de salidas de stock. La única parte de la app que la lee o la escribe."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import selectinload

from amorfi.extensiones import db
from amorfi.modelos import MovimientoDeStock, SalidaDeStock


def buscar_por_id(id_salida: int, bloquear: bool = False) -> SalidaDeStock | None:
    """La salida con ese id. Con bloquear, nadie más la puede tocar hasta confirmar o
    deshacer (así dos personas no la anulan a la vez)."""
    consulta = select(SalidaDeStock).where(SalidaDeStock.id == id_salida)
    if bloquear:
        consulta = consulta.with_for_update()
    return db.session.scalars(consulta).one_or_none()


def agregar(salida: SalidaDeStock) -> SalidaDeStock:
    """Agrega una salida nueva y la envía a la base (sin confirmar)."""
    db.session.add(salida)
    db.session.flush()
    return salida


def listar_entre(desde: datetime, hasta: datetime) -> list[SalidaDeStock]:
    """Las salidas cargadas entre esos momentos (desde incluido, hasta excluido), en orden
    de llegada, con quién las cargó y sus movimientos (y sus productos) ya leídos."""
    consulta = (
        select(SalidaDeStock)
        .where(SalidaDeStock.creado_en >= desde, SalidaDeStock.creado_en < hasta)
        .options(
            selectinload(SalidaDeStock.usuario),
            selectinload(SalidaDeStock.movimientos).selectinload(MovimientoDeStock.producto),
        )
        .order_by(SalidaDeStock.id)
    )
    return list(db.session.scalars(consulta))
