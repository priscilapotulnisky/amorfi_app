"""Confirmar o deshacer los cambios pendientes en la base.

Los servicios lo usan al terminar una operación completa. Está acá, y no en cada
servicio, porque los servicios no hablan con la base directamente.
"""

from amorfi.extensiones import db


def confirmar() -> None:
    """Guarda para siempre todos los cambios pendientes (commit)."""
    db.session.commit()


def deshacer() -> None:
    """Descarta todos los cambios pendientes (rollback)."""
    db.session.rollback()
