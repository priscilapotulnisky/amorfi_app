"""Protecciones de base que se aplican a TODOS los pedidos y respuestas."""

from flask import Flask, Response

# Ningún pedido legítimo de la API (un producto, una venta) se acerca a esto.
# Un pedido más grande se rechaza con 413, antes de leerlo entero.
TAMANO_MAXIMO_PEDIDO = 1024 * 1024  # 1 MB

# Instrucciones para el navegador que acompañan a cada respuesta.
CABECERAS_DE_SEGURIDAD = {
    # No "adivinar" el tipo de contenido: si decimos que es JSON, es JSON.
    "X-Content-Type-Options": "nosniff",
    # No mostrar nuestras respuestas dentro de otra página (evita el "clickjacking").
    "X-Frame-Options": "DENY",
    # La API solo devuelve datos: no se carga ningún script, imagen ni estilo desde ella.
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'",
    # No contarle a otros sitios desde qué dirección se llegó.
    "Referrer-Policy": "no-referrer",
    # No guardar copias de las respuestas: pueden tener datos privados (ventas, caja).
    "Cache-Control": "no-store",
}

# Solo en producción (que va por HTTPS): "usá siempre HTTPS con este sitio, durante un año".
CABECERA_HTTPS = {"Strict-Transport-Security": "max-age=31536000; includeSubDomains"}


def aplicar_seguridad(app: Flask) -> None:
    """Le agrega a la app el límite de tamaño y las cabeceras de seguridad."""
    app.config["MAX_CONTENT_LENGTH"] = TAMANO_MAXIMO_PEDIDO

    es_produccion = app.config["ENTORNO"] == "produccion"

    @app.after_request
    def agregar_cabeceras(respuesta: Response) -> Response:
        # Se ejecuta justo antes de enviar cada respuesta (también las de error).
        # Si una respuesta ya trae una de estas cabeceras, se respeta la suya: el front
        # (front.py) tiene su propia política de contenido y deja guardar sus archivos.
        for nombre, valor in CABECERAS_DE_SEGURIDAD.items():
            respuesta.headers.setdefault(nombre, valor)
        if es_produccion:
            respuesta.headers.update(CABECERA_HTTPS)
        return respuesta
