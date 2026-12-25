"""Validar el cuerpo JSON de un pedido con un esquema de Pydantic."""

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

    try:
        return esquema.model_validate(datos)
    except ValidationError as error:
        campos = [".".join(str(parte) for parte in e["loc"]) or "cuerpo" for e in error.errors()]
        raise DatosInvalidos(campos) from None
