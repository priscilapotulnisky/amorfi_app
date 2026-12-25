"""La sesión: comprobar quién es quien dice ser, y cerrar sesiones."""

from datetime import datetime
from functools import cache
from uuid import uuid4

from amorfi.modelos import Usuario
from amorfi.repositorios import sesiones_cerradas, transaccion, usuarios
from amorfi.servicios.contrasenas import hashear_contrasena, verificar_contrasena
from amorfi.servicios.usuarios import normalizar_nombre_usuario


@cache
def _hash_ficticio() -> str:
    """Un hash que no corresponde a nadie. Se calcula una sola vez y se reutiliza."""
    return hashear_contrasena("contraseña-ficticia-solo-para-igualar-tiempos")


def autenticar(nombre_usuario: str, contrasena: str) -> Usuario | None:
    """Devuelve el usuario si existe, está activo y la contraseña es correcta; si no, None.

    No dice cuál de las tres cosas falló: así nadie puede averiguar qué usuarios existen.
    """
    usuario = usuarios.buscar_por_nombre_usuario(normalizar_nombre_usuario(nombre_usuario))

    if usuario is None:
        # Aunque el usuario no exista, se verifica contra un hash cualquiera: así la
        # respuesta tarda lo mismo y el tiempo tampoco delata si el usuario existe.
        verificar_contrasena(_hash_ficticio(), contrasena)
        return None

    # Primero la contraseña y después si está activo, por el mismo motivo: que un
    # usuario desactivado tarde lo mismo que uno activo.
    if not verificar_contrasena(usuario.hash_contrasena, contrasena) or not usuario.activo:
        return None

    return usuario


def nuevo_id_de_sesion() -> str:
    """Un identificador al azar para una sesión nueva (imposible de adivinar)."""
    return uuid4().hex


def usuario_de_la_sesion(id_usuario: int, version_de_credenciales: int | None) -> Usuario | None:
    """El dueño de la sesión, si la sesión sigue valiendo; si no, None.

    Se consulta en cada pedido. La sesión deja de valer en ese mismo momento si el
    usuario ya no existe, si se lo desactivó o si se le cambió la contraseña después
    de iniciarla (su versión de credenciales ya no coincide).
    """
    usuario = usuarios.buscar_por_id(id_usuario)
    if usuario is None or not usuario.activo:
        return None
    if usuario.version_de_credenciales != version_de_credenciales:
        return None
    return usuario


def sesion_cerrada(id_sesion: str) -> bool:
    """Dice si esa sesión ya se cerró."""
    return sesiones_cerradas.esta_cerrada(id_sesion)


def cerrar_sesion(id_sesion: str, usuario_id: int, vencia_en: datetime) -> None:
    """Anota la sesión como cerrada: desde ahora, sus tokens se rechazan.

    Si ya estaba cerrada (por ejemplo, se tocó "salir" dos veces), no hace nada.
    """
    if sesiones_cerradas.esta_cerrada(id_sesion):
        return
    sesiones_cerradas.agregar(id_sesion, usuario_id, vencia_en)
    transaccion.confirmar()
