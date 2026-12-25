"""Pruebas del comando crear-administrador."""

import pytest
from click.testing import Result
from flask import Flask

from amorfi.modelos import Rol
from amorfi.repositorios import usuarios

pytestmark = pytest.mark.usefixtures("bd")

CONTRASENA = "una contraseña de prueba"


def correr_comando(app: Flask, nombre_usuario: str, contrasena: str = CONTRASENA) -> Result:
    # Lo que escribiría la persona: usuario, nombre, contraseña y repetición.
    respuestas = f"{nombre_usuario}\nAna López\n{contrasena}\n{contrasena}\n"
    return app.test_cli_runner().invoke(args=["crear-administrador"], input=respuestas)


def test_crea_un_administrador(app: Flask) -> None:
    resultado = correr_comando(app, "Ana")

    assert resultado.exit_code == 0
    assert "se creó el administrador 'ana'" in resultado.output
    usuario = usuarios.buscar_por_nombre_usuario("ana")
    assert usuario is not None
    assert usuario.rol is Rol.ADMINISTRADOR


def test_no_muestra_la_contrasena(app: Flask) -> None:
    resultado = correr_comando(app, "ana")

    assert CONTRASENA not in resultado.output


def test_rechaza_una_contrasena_corta(app: Flask) -> None:
    resultado = correr_comando(app, "ana", contrasena="corta")

    assert resultado.exit_code != 0
    assert "al menos 12 caracteres" in resultado.output
    assert usuarios.buscar_por_nombre_usuario("ana") is None


def test_rechaza_un_nombre_usuario_repetido(app: Flask) -> None:
    correr_comando(app, "ana")

    resultado = correr_comando(app, "ana")

    assert resultado.exit_code != 0
    assert "ya existe" in resultado.output
