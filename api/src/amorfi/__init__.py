"""API de la pizzería Amorfi."""

from flask import Flask

from amorfi.rutas.salud import salud


def crear_app() -> Flask:
    """Arma la app de Flask y le conecta las rutas.

    Es una "application factory": la app se crea dentro de una función
    (y no suelta en un archivo) para poder armar una con la configuración
    de desarrollo, otra para las pruebas y otra para producción.
    """
    app = Flask(__name__)

    # Todas las rutas de la API cuelgan de /api (ej.: /api/salud).
    app.register_blueprint(salud, url_prefix="/api")

    return app
