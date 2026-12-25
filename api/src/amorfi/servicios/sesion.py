"""Inicio de sesión: comprobar quién es quien dice ser."""

from functools import cache

from amorfi.modelos import Usuario
from amorfi.repositorios import usuarios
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
