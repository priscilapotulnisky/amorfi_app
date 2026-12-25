"""Funciones que usan varias pruebas: iniciar sesión y mandar pedidos como el front."""

from typing import Any

from flask.testing import FlaskClient
from werkzeug.test import TestResponse

CONTRASENA = "una contraseña de prueba"


def entrar_como(cliente: FlaskClient, nombre_usuario: str, contrasena: str = CONTRASENA) -> int:
    """Inicia sesión y devuelve el código de la respuesta."""
    respuesta = cliente.post(
        "/api/sesion", json={"nombre_usuario": nombre_usuario, "contrasena": contrasena}
    )
    return respuesta.status_code


def con_csrf(cliente: FlaskClient) -> dict[str, str]:
    """La cabecera con el código CSRF, copiado de su cookie (como lo hace el front)."""
    csrf = cliente.get_cookie("csrf_access_token")
    return {"X-CSRF-TOKEN": csrf.value} if csrf else {}


def enviar(cliente: FlaskClient, metodo: str, ruta: str, datos: Any = None) -> TestResponse:
    """Un pedido que cambia algo (POST, PATCH, PUT...), con su código CSRF."""
    return cliente.open(ruta, method=metodo, json=datos, headers=con_csrf(cliente))
