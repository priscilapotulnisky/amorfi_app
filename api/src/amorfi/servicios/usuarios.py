"""Casos de uso de los usuarios: crearlos, listarlos y modificarlos."""

from sqlalchemy.exc import IntegrityError

from amorfi.modelos import Rol, Usuario
from amorfi.repositorios import transaccion, usuarios
from amorfi.servicios.contrasenas import hashear_contrasena

# Con 12 caracteres ya cuesta mucho adivinarla; una frase como "pizza de muzza 2026" cumple.
LARGO_MINIMO_CONTRASENA = 12
# Tope para que nadie mande una contraseña enorme y haga trabajar de más a Argon2.
LARGO_MAXIMO_CONTRASENA = 128


class ContrasenaMuyCorta(Exception):
    """La contraseña no llega al largo mínimo."""

    def __init__(self) -> None:
        super().__init__(
            f"La contraseña tiene que tener al menos {LARGO_MINIMO_CONTRASENA} caracteres."
        )


class ContrasenaMuyLarga(Exception):
    """La contraseña pasa el largo máximo."""

    def __init__(self) -> None:
        super().__init__(
            f"La contraseña puede tener como máximo {LARGO_MAXIMO_CONTRASENA} caracteres."
        )


class UsuarioNoEncontrado(Exception):
    """No hay ningún usuario con ese id."""

    def __init__(self) -> None:
        super().__init__("No existe ese usuario.")


class NoPuedeQuitarseSusPermisos(Exception):
    """Un administrador intentó desactivarse o sacarse el rol a sí mismo."""

    def __init__(self) -> None:
        super().__init__("No podés desactivarte ni sacarte el rol de administrador a vos mismo.")


class NombreDeUsuarioEnUso(Exception):
    """Ya hay un usuario con ese nombre de usuario."""

    def __init__(self, nombre_usuario: str) -> None:
        super().__init__(f"El nombre de usuario '{nombre_usuario}' ya existe.")
        self.nombre_usuario = nombre_usuario


def normalizar_nombre_usuario(nombre_usuario: str) -> str:
    """Sin espacios en los bordes y en minúsculas: " Priscila " -> "priscila"."""
    return nombre_usuario.strip().lower()


def controlar_largo_de_contrasena(contrasena: str) -> None:
    """Lanza ContrasenaMuyCorta o ContrasenaMuyLarga si no respeta los largos."""
    if len(contrasena) < LARGO_MINIMO_CONTRASENA:
        raise ContrasenaMuyCorta()
    if len(contrasena) > LARGO_MAXIMO_CONTRASENA:
        raise ContrasenaMuyLarga()


def crear_usuario(nombre_usuario: str, nombre: str, contrasena: str, rol: Rol) -> Usuario:
    """Crea un usuario nuevo y lo guarda.

    La contraseña llega en texto plano y se guarda solo su hash.
    Lanza ContrasenaMuyCorta o ContrasenaMuyLarga si no respeta los largos, y
    NombreDeUsuarioEnUso si el nombre de usuario ya existe.
    """
    controlar_largo_de_contrasena(contrasena)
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


def listar_usuarios() -> list[Usuario]:
    """Todos los usuarios, activos e inactivos, ordenados por nombre."""
    return usuarios.listar()


def buscar_usuario(id_usuario: int) -> Usuario:
    """El usuario con ese id. Lanza UsuarioNoEncontrado si no existe."""
    usuario = usuarios.buscar_por_id(id_usuario)
    if usuario is None:
        raise UsuarioNoEncontrado()
    return usuario


def modificar_usuario(
    id_usuario: int,
    id_de_quien_modifica: int,
    nombre: str | None = None,
    rol: Rol | None = None,
    activo: bool | None = None,
) -> Usuario:
    """Cambia el nombre, el rol o el estado de un usuario. None = no cambiar.

    Un administrador no puede desactivarse ni sacarse el rol a sí mismo: así siempre
    queda al menos un administrador activo que pueda entrar a arreglar las cosas.
    Si se desactiva a alguien, sus sesiones dejan de servir en el próximo pedido.
    """
    usuario = buscar_usuario(id_usuario)

    es_a_si_mismo = usuario.id == id_de_quien_modifica
    se_quita_permisos = activo is False or (rol is not None and rol is not Rol.ADMINISTRADOR)
    if es_a_si_mismo and se_quita_permisos:
        raise NoPuedeQuitarseSusPermisos()

    if nombre is not None:
        usuario.nombre = nombre.strip()
    if rol is not None:
        usuario.rol = rol
    if activo is not None:
        usuario.activo = activo

    transaccion.confirmar()
    return usuario


def cambiar_contrasena(id_usuario: int, contrasena_nueva: str) -> None:
    """Le pone una contraseña nueva a un usuario y corta todas sus sesiones abiertas."""
    controlar_largo_de_contrasena(contrasena_nueva)
    usuario = buscar_usuario(id_usuario)

    usuario.hash_contrasena = hashear_contrasena(contrasena_nueva)
    # Los tokens llevan la versión anterior: desde ahora se rechazan.
    usuario.version_de_credenciales += 1

    transaccion.confirmar()
