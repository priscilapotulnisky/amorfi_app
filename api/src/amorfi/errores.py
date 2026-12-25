"""Respuestas de error uniformes: todos los errores salen en JSON y con el mismo formato.

    {"error": {"codigo": "no_encontrado", "mensaje": "La ruta pedida no existe."}}

- "codigo" es fijo y en minúsculas: el front lo usa para decidir qué hacer.
- "mensaje" está pensado para mostrárselo a una persona.

Ante un error inesperado, el cliente recibe un mensaje genérico y el detalle
técnico va solo a los logs: nunca se muestra cómo está hecha la app por dentro.
"""

from flask import Flask, Response, jsonify
from werkzeug.exceptions import HTTPException

# Código y mensaje para cada error HTTP que la API puede devolver.
ERRORES_HTTP: dict[int, tuple[str, str]] = {
    400: ("pedido_invalido", "El pedido tiene datos inválidos."),
    401: ("no_autenticado", "Tenés que iniciar sesión."),
    403: ("sin_permiso", "No tenés permiso para hacer esto."),
    404: ("no_encontrado", "La ruta pedida no existe."),
    405: ("metodo_no_permitido", "Esta ruta no acepta ese tipo de pedido."),
    413: ("pedido_muy_grande", "El pedido es demasiado grande."),
    429: ("demasiados_intentos", "Demasiados intentos. Esperá un rato y probá de nuevo."),
}

ERROR_INTERNO = ("error_interno", "Ocurrió un error inesperado. Probá de nuevo en un rato.")


class DatosInvalidos(Exception):
    """Los datos que mandó el cliente no cumplen el esquema (falta un campo, sobra uno...).

    "campos" dice cuáles están mal, para que el front pueda marcarlos.
    """

    def __init__(self, campos: list[str]) -> None:
        super().__init__(f"Datos inválidos en: {', '.join(campos)}")
        self.campos = campos


def respuesta_de_error(
    codigo: str, mensaje: str, estado: int, **extra: object
) -> tuple[Response, int]:
    """Arma una respuesta de error con el formato común (más datos extra, si hacen falta)."""
    return jsonify(error={"codigo": codigo, "mensaje": mensaje, **extra}), estado


def registrar_manejadores_de_errores(app: Flask) -> None:
    """Le enseña a la app a responder los errores en JSON."""

    @app.errorhandler(HTTPException)
    def manejar_error_http(error: HTTPException) -> tuple[Response, int]:
        # Errores "esperables": ruta inexistente, método equivocado, etc.
        estado = error.code or 500
        codigo, mensaje = ERRORES_HTTP.get(estado, ERROR_INTERNO)
        return respuesta_de_error(codigo, mensaje, estado)

    @app.errorhandler(DatosInvalidos)
    def manejar_datos_invalidos(error: DatosInvalidos) -> tuple[Response, int]:
        codigo, mensaje = ERRORES_HTTP[400]
        return respuesta_de_error(codigo, mensaje, 400, campos=error.campos)

    @app.errorhandler(Exception)
    def manejar_error_inesperado(error: Exception) -> tuple[Response, int]:
        # Un error que no esperábamos (un bug). El detalle completo, con la línea
        # exacta donde ocurrió, va al log; al cliente, solo un mensaje genérico.
        app.logger.exception("Error inesperado: %s", error)
        codigo, mensaje = ERROR_INTERNO
        return respuesta_de_error(codigo, mensaje, 500)
