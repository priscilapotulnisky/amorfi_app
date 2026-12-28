"""El front (Vue) ya armado, servido por la misma app que la API.

En la nube hay una sola app: lo que empieza con /api es la API, y todo lo demás es el
front. Así el navegador ve un solo sitio y las cookies de sesión (Strict) funcionan.
Mientras se desarrolla no hace falta: el front lo sirve Vite.
"""

from pathlib import Path

from flask import Flask, Response, abort, send_from_directory
from werkzeug.security import safe_join

# Donde "npm run build" deja el front armado: web/dist (cuatro niveles arriba de este archivo).
CARPETA_DEL_FRONT = Path(__file__).resolve().parents[3] / "web" / "dist"

# Los archivos de assets/ llevan un código en el nombre que cambia con cada versión
# (ej.: index-vlGAZLjL.js), así que el navegador los puede guardar un año sin preguntar.
UN_ANIO = 365 * 24 * 60 * 60

# Qué puede cargar la página: solo cosas de este mismo sitio (y las imágenes "data:").
# Es más abierta que la de la API, que no carga nada, pero igual bloquea scripts de afuera.
POLITICA_DEL_FRONT = (
    "default-src 'self'; img-src 'self' data:; base-uri 'self'; "
    "form-action 'self'; frame-ancestors 'none'"
)


def servir_front(app: Flask, carpeta: Path) -> None:
    """Agrega a la app las rutas que devuelven el front armado que está en `carpeta`."""

    @app.get("/", defaults={"ruta": ""})
    @app.get("/<path:ruta>")
    def front(ruta: str) -> Response:
        # Una ruta de la API que no existe sigue siendo un error de la API (en JSON).
        if ruta == "api" or ruta.startswith("api/"):
            abort(404)

        # safe_join devuelve None si la ruta intenta salir de la carpeta (ej.: "../.env").
        archivo = safe_join(str(carpeta), ruta) if ruta else None
        if archivo and Path(archivo).is_file():
            vigencia = UN_ANIO if ruta.startswith("assets/") else None
            respuesta = send_from_directory(carpeta, ruta, max_age=vigencia)
        else:
            # Las pantallas (/vender, /caja…) no son archivos: las arma Vue a partir de
            # index.html. Siempre se revisa que sea la última versión.
            respuesta = send_from_directory(carpeta, "index.html")
        respuesta.headers["Content-Security-Policy"] = POLITICA_DEL_FRONT
        return respuesta
