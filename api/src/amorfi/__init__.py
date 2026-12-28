"""API de la pizzería Amorfi."""

import os

from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix

from amorfi.autenticacion import configurar_autenticacion
from amorfi.comandos import registrar_comandos
from amorfi.configuracion import obtener_configuracion
from amorfi.errores import registrar_manejadores_de_errores
from amorfi.extensiones import iniciar_extensiones
from amorfi.front import CARPETA_DEL_FRONT, servir_front
from amorfi.rutas.caja import caja
from amorfi.rutas.pedidos import pedidos
from amorfi.rutas.productos import productos
from amorfi.rutas.promos import promos
from amorfi.rutas.resumen import resumen
from amorfi.rutas.salud import salud
from amorfi.rutas.sesion import sesion
from amorfi.rutas.stock import stock
from amorfi.rutas.usuarios import usuarios
from amorfi.rutas.ventas import ventas
from amorfi.seguridad import aplicar_seguridad


def crear_app(entorno: str | None = None) -> Flask:
    """Arma la app de Flask y le conecta las rutas.

    Es una "application factory": la app se crea dentro de una función
    (y no suelta en un archivo) para poder armar una con la configuración
    de desarrollo, otra para las pruebas y otra para producción.

    Si no se indica el entorno, se lee de la variable ENTORNO. Si tampoco
    está, se usa "produccion": ante la duda, la configuración más exigente.
    """
    entorno_elegido = entorno or os.environ.get("ENTORNO", "produccion")

    app = Flask(__name__)
    app.config.from_object(obtener_configuracion(entorno_elegido))

    if entorno_elegido == "produccion":
        # En la nube, los pedidos pasan por intermediarios antes de llegar: Cloudflare y dos
        # "proxies" de Render. X-Forwarded-For llega con tres direcciones (visto en los logs):
        #     "quien pide, Cloudflare (cambia en cada pedido), proxy interno de Render (10.x)"
        # ProxyFix toma la de quien pide, contando 3 desde el final (sin esto, el límite de
        # intentos del login no distingue a las personas), y que la conexión es HTTPS.
        # Se cuenta desde el final porque eso lo agregan los intermediarios: una dirección
        # falsa que mande alguien queda antes y no se usa. Si Render cambia sus
        # intermediarios, los logins fallidos lo muestran (ver rutas/sesion.py).
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=3, x_proto=1)  # type: ignore[method-assign]

    # Base de datos.
    iniciar_extensiones(app)

    # Límite de tamaño de los pedidos y cabeceras de seguridad en cada respuesta.
    aplicar_seguridad(app)

    # Todos los errores salen en JSON, con el mismo formato.
    registrar_manejadores_de_errores(app)
    configurar_autenticacion(app)

    # Comandos de la terminal (ej.: flask crear-administrador).
    registrar_comandos(app)

    # Todas las rutas de la API cuelgan de /api (ej.: /api/salud).
    app.register_blueprint(salud, url_prefix="/api")
    app.register_blueprint(sesion, url_prefix="/api")
    app.register_blueprint(usuarios, url_prefix="/api")
    app.register_blueprint(productos, url_prefix="/api")
    app.register_blueprint(ventas, url_prefix="/api")
    app.register_blueprint(promos, url_prefix="/api")
    app.register_blueprint(stock, url_prefix="/api")
    app.register_blueprint(caja, url_prefix="/api")
    app.register_blueprint(resumen, url_prefix="/api")
    app.register_blueprint(pedidos, url_prefix="/api")

    # Todo lo que no es /api es el front (va al final: es la ruta que atrapa el resto).
    if app.config["SERVIR_FRONT"]:
        servir_front(app, CARPETA_DEL_FRONT)

    return app
