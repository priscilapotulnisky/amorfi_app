"""Acceso a la tabla de usuarios. La única parte de la app que la lee o la escribe.

No hay reglas del negocio acá (por ejemplo, pasar el nombre de usuario a minúsculas
o decidir quién puede crear usuarios): eso es de los servicios.

Los repositorios no confirman (commit) los cambios: lo decide el servicio, que es
quien sabe cuándo terminó una operación completa.
"""

from sqlalchemy import select

from amorfi.extensiones import db
from amorfi.modelos import Usuario


def buscar_por_id(id_usuario: int) -> Usuario | None:
    """El usuario con ese id, o None si no existe."""
    return db.session.get(Usuario, id_usuario)


def buscar_por_nombre_usuario(nombre_usuario: str) -> Usuario | None:
    """El usuario con ese nombre de usuario, o None si no existe."""
    consulta = select(Usuario).where(Usuario.nombre_usuario == nombre_usuario)
    return db.session.scalars(consulta).one_or_none()


def listar() -> list[Usuario]:
    """Todos los usuarios (activos e inactivos), ordenados por nombre."""
    consulta = select(Usuario).order_by(Usuario.nombre)
    return list(db.session.scalars(consulta))


def agregar(usuario: Usuario) -> Usuario:
    """Agrega un usuario nuevo y lo envía a la base (sin confirmar).

    El flush lo manda a la base dentro de la transacción: así ya tiene su id y, si
    viola una regla (por ejemplo, un nombre de usuario repetido), el error salta acá.
    """
    db.session.add(usuario)
    db.session.flush()
    return usuario
