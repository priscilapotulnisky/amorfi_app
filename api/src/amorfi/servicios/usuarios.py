"""Casos de uso de los usuarios: crearlos (y más adelante listarlos, desactivarlos...)."""

from sqlalchemy.exc import IntegrityError

from amorfi.modelos import Rol, Usuario
from amorfi.repositorios import transaccion, usuarios
from amorfi.servicios.contrasenas import hashear_contrasena


class NombreDeUsuarioEnUso(Exception):
    """Ya hay un usuario con ese nombre de usuario."""

    def __init__(self, nombre_usuario: str) -> None:
        super().__init__(f"El nombre de usuario '{nombre_usuario}' ya existe.")
        self.nombre_usuario = nombre_usuario


def normalizar_nombre_usuario(nombre_usuario: str) -> str:
    """Sin espacios en los bordes y en minúsculas: " Priscila " -> "priscila"."""
    return nombre_usuario.strip().lower()


def crear_usuario(nombre_usuario: str, nombre: str, contrasena: str, rol: Rol) -> Usuario:
    """Crea un usuario nuevo y lo guarda.

    La contraseña llega en texto plano y se guarda solo su hash.
    Lanza NombreDeUsuarioEnUso si el nombre de usuario ya existe.
    """
    nombre_usuario = normalizar_nombre_usuario(nombre_usuario)

    # Revisar antes da un error claro en el caso normal...
    if usuarios.buscar_por_nombre_usuario(nombre_usuario) is not None:
        raise NombreDeUsuarioEnUso(nombre_usuario)

    usuario = Usuario(
        nombre_usuario=nombre_usuario,
        nombre=nombre.strip(),
        hash_contrasena=hashear_contrasena(contrasena),
        rol=rol,
    )
    try:
        usuarios.agregar(usuario)
    except IntegrityError:
        # ...pero si dos personas crean el mismo usuario a la vez, las dos pasan la
        # revisión de arriba. Ahí la regla de la base (nombre único) frena a la segunda.
        transaccion.deshacer()
        raise NombreDeUsuarioEnUso(nombre_usuario) from None

    transaccion.confirmar()
    return usuario
