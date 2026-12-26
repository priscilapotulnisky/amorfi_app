"""Validar lo que llega en un pedido (el cuerpo JSON o los parámetros de la dirección)."""

from flask import request
from pydantic import BaseModel, ValidationError

from amorfi.errores import DatosInvalidos


def validar_json[Esquema: BaseModel](esquema: type[Esquema]) -> Esquema:
    """Lee el JSON del pedido y lo valida con el esquema.

    Si no es JSON o no cumple el esquema, lanza DatosInvalidos (la API responde 400
    diciendo qué campos están mal). Si está bien, devuelve los datos ya validados.
    """
    datos = request.get_json(silent=True)
    if datos is None:
        raise DatosInvalidos(["cuerpo"])

    return validar(esquema, datos)


def validar_consulta[Esquema: BaseModel](esquema: type[Esquema]) -> Esquema:
    """Valida los parámetros de la dirección (ej.: /api/ventas?desde=2026-12-01&pagina=2).

    Llegan siempre como texto: el esquema los convierte (ej.: "2" a 2) y los controla.
    """
    return validar(esquema, request.args.to_dict())


def validar[Esquema: BaseModel](esquema: type[Esquema], datos: object) -> Esquema:
    """Valida con el esquema; si algo está mal, lanza DatosInvalidos con los campos."""
    try:
        return esquema.model_validate(datos)
    except ValidationError as error:
        campos = [".".join(str(parte) for parte in e["loc"]) or "cuerpo" for e in error.errors()]
        raise DatosInvalidos(campos) from None
