"""Cómo se comporta el JWT en cada pedido: a quién pertenece, si sigue valiendo y
qué responder cuando no.

flask-jwt-extended llama a estas funciones solo, en cada ruta protegida.
"""

from collections.abc import Callable
from functools import wraps
from typing import Any, Protocol, cast

from flask import Flask, Response, abort
from flask_jwt_extended import get_current_user, jwt_required
from flask_jwt_extended.exceptions import CSRFError

from amorfi.errores import ERRORES_HTTP, respuesta_de_error
from amorfi.extensiones import jwt
from amorfi.modelos import Rol, Usuario
from amorfi.servicios import sesion as servicio_sesion

# El contenido de un token ya leído (identidad, vencimiento, id de sesión...).
type Contenido = dict[str, Any]

SESION_CERRADA = ("sesion_cerrada", "La sesión se cerró. Iniciá sesión de nuevo.")


@jwt.token_in_blocklist_loader
def token_revocado(_cabecera: Contenido, contenido: Contenido) -> bool:
    """Un token no sirve si su sesión se cerró (o si no trae sesión, por las dudas)."""
    id_sesion = contenido.get("sesion")
    return id_sesion is None or servicio_sesion.sesion_cerrada(id_sesion)


@jwt.user_lookup_loader
def buscar_usuario(_cabecera: Contenido, contenido: Contenido) -> Usuario | None:
    """El usuario dueño del token. Si ya no existe, se desactivó o cambió su contraseña
    después de iniciar la sesión, el token no sirve."""
    return servicio_sesion.usuario_de_la_sesion(int(contenido["sub"]), contenido.get("version"))


# --- Decoradores para las rutas ---
# Envuelven a jwt_required, que no declara sus tipos: así mypy sigue revisando
# las rutas que los usan.


def requiere_sesion[**Parametros, Resultado](
    ruta: Callable[Parametros, Resultado],
) -> Callable[Parametros, Resultado]:
    """La ruta exige un token de acceso válido (y el código CSRF si cambia algo)."""
    return cast(Callable[Parametros, Resultado], jwt_required()(ruta))


def requiere_renovacion[**Parametros, Resultado](
    ruta: Callable[Parametros, Resultado],
) -> Callable[Parametros, Resultado]:
    """La ruta exige el token de renovación (solo para renovar y cerrar la sesión)."""
    return cast(Callable[Parametros, Resultado], jwt_required(refresh=True)(ruta))


class Decorador(Protocol):
    """Algo que recibe una ruta y devuelve otra con los mismos parámetros y resultado."""

    def __call__[**Parametros, Resultado](
        self, ruta: Callable[Parametros, Resultado], /
    ) -> Callable[Parametros, Resultado]: ...


def requiere_rol(*roles: Rol) -> Decorador:
    """La ruta exige sesión y, además, uno de los roles indicados. Si no, responde 403.

    El rol se lee del usuario en la base (ya cargado en cada pedido), no del token:
    si un administrador le cambia el rol a alguien, vale en ese mismo momento.

    Uso:
        @requiere_rol(Rol.ADMINISTRADOR)
        @requiere_rol(Rol.ADMINISTRADOR, Rol.EMPLEADO)
    """
    if not roles:
        raise ValueError("requiere_rol necesita al menos un rol.")

    def decorador[**Parametros, Resultado](
        ruta: Callable[Parametros, Resultado],
    ) -> Callable[Parametros, Resultado]:
        @wraps(ruta)
        def ruta_con_permiso(*args: Parametros.args, **kwargs: Parametros.kwargs) -> Resultado:
            usuario: Usuario = get_current_user()
            if usuario.rol not in roles:
                abort(403)
            return ruta(*args, **kwargs)

        # Primero se exige la sesión (y el CSRF); después, el rol.
        return requiere_sesion(ruta_con_permiso)

    return decorador


# --- Respuestas de error: con nuestro formato y en español ---


@jwt.unauthorized_loader
def sin_token(_motivo: str) -> tuple[Response, int]:
    codigo, mensaje = ERRORES_HTTP[401]
    return respuesta_de_error(codigo, mensaje, 401)


@jwt.invalid_token_loader
def token_invalido(_motivo: str) -> tuple[Response, int]:
    # Un token roto o con la firma alterada: se responde igual que si no hubiera token.
    codigo, mensaje = ERRORES_HTTP[401]
    return respuesta_de_error(codigo, mensaje, 401)


@jwt.expired_token_loader
def token_vencido(_cabecera: Contenido, contenido: Contenido) -> tuple[Response, int]:
    # Si venció el de acceso, el front lo renueva solo. Si venció el de renovación,
    # pasaron las 12 horas: hay que volver a iniciar sesión.
    if contenido["type"] == "access":
        return respuesta_de_error("token_vencido", "El acceso venció. Renovalo.", 401)
    return respuesta_de_error("sesion_vencida", "La sesión venció. Iniciá sesión de nuevo.", 401)


@jwt.revoked_token_loader
def token_de_sesion_cerrada(_cabecera: Contenido, _contenido: Contenido) -> tuple[Response, int]:
    return respuesta_de_error(*SESION_CERRADA, 401)


@jwt.user_lookup_error_loader
def usuario_no_disponible(_cabecera: Contenido, _contenido: Contenido) -> tuple[Response, int]:
    return respuesta_de_error(*SESION_CERRADA, 401)


def configurar_autenticacion(app: Flask) -> None:
    """Registra la respuesta al error de CSRF (las demás quedan registradas arriba)."""

    @app.errorhandler(CSRFError)
    def falta_codigo_csrf(_error: CSRFError) -> tuple[Response, int]:
        # El pedido traía la cookie, pero no el código CSRF en la cabecera: o hay un
        # error en el front, o es otra página intentando hacerse pasar por nosotros.
        return respuesta_de_error(
            "csrf_invalido", "Falta el código de seguridad del pedido. Recargá la página.", 403
        )
