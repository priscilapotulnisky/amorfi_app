"""Acceso a las tablas de promos. La única parte de la app que las lee o las escribe."""

from sqlalchemy import func, select

from amorfi.extensiones import db
from amorfi.modelos import Promo


def buscar_por_id(id_promo: int) -> Promo | None:
    return db.session.get(Promo, id_promo)


def buscar_por_nombre(nombre: str) -> Promo | None:
    """La promo con ese nombre, sin distinguir mayúsculas."""
    consulta = select(Promo).where(func.lower(Promo.nombre) == nombre.lower())
    return db.session.scalars(consulta).one_or_none()


def listar(solo_activas: bool = False) -> list[Promo]:
    """Las promos (con sus componentes), ordenadas por id: todas, o solo las activas."""
    consulta = select(Promo).order_by(Promo.id)
    if solo_activas:
        consulta = consulta.where(Promo.activo)
    return list(db.session.scalars(consulta))


def agregar(promo: Promo) -> Promo:
    """Agrega una promo nueva, con sus componentes (sin confirmar)."""
    db.session.add(promo)
    db.session.flush()
    return promo
