"""Preparación común a todas las pruebas (pytest lee este archivo solo, antes que las demás)."""

from collections.abc import Iterator

import pytest
from argon2 import PasswordHasher
from dotenv import load_dotenv
from flask import Flask
from flask.testing import FlaskClient

import amorfi.modelos  # noqa: F401  (registra las tablas en db.metadata)
from amorfi import crear_app
from amorfi.extensiones import db, limitador
from amorfi.servicios import contrasenas

# Carga el .env para que las pruebas encuentren DATABASE_URL_PRUEBAS.
# Flask lo hace solo con "flask run", pero pytest no.
load_dotenv()


@pytest.fixture(scope="session", autouse=True)
def argon2_liviano() -> Iterator[None]:
    """En las pruebas, Argon2 usa el mínimo de tiempo y memoria.

    En la app real cada hash tarda una fracción de segundo a propósito (para que adivinar
    contraseñas sea impracticable). Acá eso solo haría lentas las pruebas, y lo que se
    prueba es la lógica, no la fuerza del hash. Solo cambia mientras corren las pruebas:
    el código de la app no se toca.
    """
    liviano = PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)
    with pytest.MonkeyPatch.context() as parche:
        parche.setattr(contrasenas, "_hasheador", liviano)
        yield


@pytest.fixture(scope="session")
def app() -> Iterator[Flask]:
    """Una app de pruebas para toda la corrida, con las tablas recién creadas.

    Usa la base de pruebas (la configuración exige "prueba" en el nombre, así que
    nunca puede borrar la de desarrollo). Se crean las tablas al empezar y se borran
    al terminar.
    """
    app = crear_app("pruebas")
    with app.app_context():
        db.drop_all()  # por si quedó algo de una corrida anterior que se cortó
        db.create_all()
    yield app
    with app.app_context():
        db.drop_all()


@pytest.fixture
def bd(app: Flask) -> Iterator[None]:
    """Deja la base lista para las pruebas que la usan.

    Al terminar cada prueba deshace lo pendiente y vacía todas las tablas,
    para que ninguna prueba dependa de lo que dejó otra.
    """
    with app.app_context():
        yield
        db.session.rollback()
        for tabla in reversed(db.metadata.sorted_tables):
            db.session.execute(tabla.delete())
        db.session.commit()


@pytest.fixture
def cliente(app: Flask) -> FlaskClient:
    """Un "navegador" de prueba para hacerle pedidos a la API (guarda las cookies).

    Antes pone en cero el contador de intentos: si no, los logins de una prueba
    se sumarían a los de la anterior.
    """
    limitador.reset()
    return app.test_client()
