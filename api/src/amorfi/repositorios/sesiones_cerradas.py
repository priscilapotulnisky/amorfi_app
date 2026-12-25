"""Acceso a la tabla de sesiones cerradas."""

from datetime import datetime

from amorfi.extensiones import db
from amorfi.modelos import SesionCerrada


def esta_cerrada(id_sesion: str) -> bool:
    """Dice si esa sesión ya se cerró."""
    return db.session.get(SesionCerrada, id_sesion) is not None


def agregar(id_sesion: str, usuario_id: int, vencia_en: datetime) -> None:
    """Anota una sesión como cerrada (sin confirmar)."""
    db.session.add(SesionCerrada(id_sesion=id_sesion, usuario_id=usuario_id, vencia_en=vencia_en))
    db.session.flush()
