"""Rutas de la sesión: iniciarla, consultarla, renovarla y cerrarla."""

from datetime import UTC, datetime

from flask import Blueprint, Response, current_app, jsonify, request
from flask_jwt_extended import (
    create_access_token,
    create_refresh_token,
    get_current_user,
    get_jwt,
    set_access_cookies,
    set_refresh_cookies,
    unset_jwt_cookies,
)

from amorfi.autenticacion import requiere_renovacion, requiere_sesion
from amorfi.errores import respuesta_de_error
from amorfi.esquemas.sesion import DatosDeInicioDeSesion, UsuarioEnSesion
from amorfi.extensiones import limitador
from amorfi.modelos import Usuario
from amorfi.rutas.validacion import validar_json
from amorfi.servicios import sesion as servicio_sesion

sesion = Blueprint("sesion", __name__)

# Intentos fallidos de login permitidos desde una misma dirección de internet.
# Al pasarlo, la API responde 429 hasta que pase el minuto.
LIMITE_DE_INTENTOS_FALLIDOS = "5 per minute"


def respuesta_con_usuario(usuario: Usuario) -> Response:
    """Los datos públicos del usuario, en JSON (nunca el hash)."""
    return jsonify(UsuarioEnSesion.model_validate(usuario).model_dump(mode="json"))


def direcciones_recibidas() -> str:
    """La lista de direcciones (X-Forwarded-For) tal como llegó, antes de que ProxyFix la
    procese. Sirve para revisar qué intermediarios hay delante de la app."""
    original = request.environ.get("werkzeug.proxy_fix.orig", {})
    return original.get("HTTP_X_FORWARDED_FOR") or request.headers.get("X-Forwarded-For", "-")


def registrar_login_fallido(nombre_usuario: str) -> None:
    """Deja en los logs cada intento fallido: qué usuario y desde qué dirección.

    Es un registro de seguridad (para ver si alguien prueba contraseñas). Nunca se anota
    la contraseña. Se usa %r para que un texto con saltos de línea no arme líneas falsas.
    """
    current_app.logger.warning(
        "Login fallido para %r desde %r (X-Forwarded-For: %r; CF-Connecting-IP: %r)",
        nombre_usuario,
        request.remote_addr,
        direcciones_recibidas(),
        request.headers.get("CF-Connecting-IP", "-"),
    )


def fallo_el_login(respuesta: Response) -> bool:
    """Solo cuentan los intentos fallidos: entrar bien no gasta intentos."""
    return respuesta.status_code == 401


@sesion.post("/sesion")
@limitador.limit(LIMITE_DE_INTENTOS_FALLIDOS, deduct_when=fallo_el_login)
def iniciar_sesion() -> Response | tuple[Response, int]:
    """Recibe usuario y contraseña; si son correctos, deja los tokens en las cookies."""
    datos = validar_json(DatosDeInicioDeSesion)

    usuario = servicio_sesion.autenticar(datos.nombre_usuario, datos.contrasena)
    if usuario is None:
        registrar_login_fallido(datos.nombre_usuario)
        # Siempre el mismo mensaje, falle lo que falle.
        return respuesta_de_error(
            "credenciales_invalidas", "Usuario o contraseña incorrectos.", 401
        )

    # Dentro de los tokens van el id del usuario ("identidad"), el id de esta sesión
    # (lo que se anota al cerrarla) y la versión de sus credenciales (si cambia la
    # contraseña, estos tokens dejan de servir).
    identidad = str(usuario.id)
    datos_extra = {
        "sesion": servicio_sesion.nuevo_id_de_sesion(),
        "version": usuario.version_de_credenciales,
    }
    respuesta = respuesta_con_usuario(usuario)
    set_access_cookies(
        respuesta, create_access_token(identity=identidad, additional_claims=datos_extra)
    )
    set_refresh_cookies(
        respuesta, create_refresh_token(identity=identidad, additional_claims=datos_extra)
    )
    return respuesta


@sesion.get("/sesion")
@requiere_sesion
def consultar_sesion() -> Response:
    """Quién está en sesión. El front lo usa al abrir la app para saber si ya entró."""
    return respuesta_con_usuario(get_current_user())


@sesion.post("/sesion/renovar")
@requiere_renovacion
def renovar_sesion() -> Response:
    """Con el token de renovación, entrega un token de acceso nuevo de 15 minutos.

    El de renovación no se cambia: la sesión sigue venciendo a las 12 horas del login.
    """
    contenido = get_jwt()
    respuesta = respuesta_con_usuario(get_current_user())
    nuevo_acceso = create_access_token(
        identity=contenido["sub"],
        additional_claims={"sesion": contenido["sesion"], "version": contenido["version"]},
    )
    set_access_cookies(respuesta, nuevo_acceso)
    return respuesta


@sesion.delete("/sesion")
@requiere_renovacion
def cerrar_sesion() -> Response:
    """Cierra la sesión: la anota como cerrada en la base y borra las cookies."""
    contenido = get_jwt()
    servicio_sesion.cerrar_sesion(
        id_sesion=contenido["sesion"],
        usuario_id=int(contenido["sub"]),
        vencia_en=datetime.fromtimestamp(contenido["exp"], UTC),
    )
    respuesta = Response(status=204)  # 204: salió bien y no hay nada que devolver.
    unset_jwt_cookies(respuesta)
    return respuesta
