"""Rutas de la sesión: iniciarla (y más adelante renovarla y cerrarla)."""

from flask import Blueprint, Response, jsonify
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    set_access_cookies,
    set_refresh_cookies,
)

from amorfi.errores import respuesta_de_error
from amorfi.esquemas.sesion import DatosDeInicioDeSesion, UsuarioEnSesion
from amorfi.rutas.validacion import validar_json
from amorfi.servicios import sesion as servicio_sesion

sesion = Blueprint("sesion", __name__)


@sesion.post("/sesion")
def iniciar_sesion() -> Response | tuple[Response, int]:
    """Recibe usuario y contraseña; si son correctos, deja los tokens en las cookies."""
    datos = validar_json(DatosDeInicioDeSesion)

    usuario = servicio_sesion.autenticar(datos.nombre_usuario, datos.contrasena)
    if usuario is None:
        # Siempre el mismo mensaje, falle lo que falle.
        return respuesta_de_error(
            "credenciales_invalidas", "Usuario o contraseña incorrectos.", 401
        )

    # La "identidad" que va dentro de los tokens es el id del usuario (como texto).
    identidad = str(usuario.id)
    respuesta = jsonify(UsuarioEnSesion.model_validate(usuario).model_dump(mode="json"))
    set_access_cookies(respuesta, create_access_token(identity=identidad))
    set_refresh_cookies(respuesta, create_refresh_token(identity=identidad))
    return respuesta
