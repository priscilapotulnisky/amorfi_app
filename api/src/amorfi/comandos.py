"""Comandos de la terminal propios de la app (se corren con "flask ...").

Ejemplos, desde la carpeta api/:
    uv run flask --app "amorfi:crear_app()" crear-administrador
    uv run flask --app "amorfi:crear_app()" cargar-carta
"""

import click
from flask import Flask

from amorfi.datos_iniciales import leer_carta
from amorfi.modelos import Rol
from amorfi.servicios.productos import cargar_carta as cargar_productos
from amorfi.servicios.usuarios import (
    ContrasenaMuyCorta,
    ContrasenaMuyLarga,
    NombreDeUsuarioEnUso,
    crear_usuario,
)


@click.command("crear-administrador")
def crear_administrador() -> None:
    """Crea un usuario administrador (por ejemplo, el primero de todos)."""
    nombre_usuario = click.prompt("Nombre de usuario (con el que va a entrar)")
    nombre = click.prompt("Nombre para mostrar")
    # La contraseña se pide acá y no como opción del comando (--contrasena ...) a propósito:
    # así no se ve en pantalla ni queda guardada en el historial de la terminal.
    contrasena = click.prompt(
        "Contraseña", hide_input=True, confirmation_prompt="Repetí la contraseña"
    )

    try:
        usuario = crear_usuario(nombre_usuario, nombre, contrasena, Rol.ADMINISTRADOR)
    except (ContrasenaMuyCorta, ContrasenaMuyLarga, NombreDeUsuarioEnUso) as error:
        # ClickException muestra el mensaje sin el detalle técnico y termina con error.
        raise click.ClickException(str(error)) from None

    click.echo(f"Listo: se creó el administrador '{usuario.nombre_usuario}'.")


@click.command("cargar-carta")
def cargar_carta() -> None:
    """Carga los productos de la carta (datos/carta.json). Los que ya existen se saltean."""
    creados, salteados = cargar_productos(leer_carta())
    click.echo(f"Listo: {creados} productos cargados, {salteados} ya existían.")


def registrar_comandos(app: Flask) -> None:
    """Suma los comandos de la app a "flask"."""
    app.cli.add_command(crear_administrador)
    app.cli.add_command(cargar_carta)
