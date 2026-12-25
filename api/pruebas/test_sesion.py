"""Pruebas de la sesión ya iniciada: consultarla, renovarla y cerrarla."""

from datetime import timedelta

import pytest
from flask import Flask
from flask.testing import FlaskClient
from flask_jwt_extended import create_access_token

from amorfi.modelos import Rol
from amorfi.repositorios import transaccion, usuarios
from amorfi.servicios.usuarios import crear_usuario

CONTRASENA = "una contraseña de prueba"
ACCESO = "access_token_cookie"
RENOVACION = "refresh_token_cookie"


@pytest.fixture
def cliente_en_sesion(bd: None, cliente: FlaskClient) -> FlaskClient:
    """Un cliente que ya inició sesión como "ana"."""
    crear_usuario("ana", "Ana López", CONTRASENA, Rol.EMPLEADO)
    respuesta = cliente.post(
        "/api/sesion", json={"nombre_usuario": "ana", "contrasena": CONTRASENA}
    )
    assert respuesta.status_code == 200
    return cliente


def leer_cookie(cliente: FlaskClient, nombre: str) -> str:
    """El valor de una cookie que el cliente tiene guardada."""
    camino = {ACCESO: "/api/", RENOVACION: "/api/sesion"}.get(nombre, "/")
    cookie = cliente.get_cookie(nombre, path=camino)
    assert cookie is not None, f"falta la cookie {nombre}"
    return cookie.value


def cabecera_csrf(cliente: FlaskClient, cookie_csrf: str) -> dict[str, str]:
    """Lo que hace el front: copia el código CSRF de su cookie a la cabecera."""
    return {"X-CSRF-TOKEN": leer_cookie(cliente, cookie_csrf)}


def renovar(cliente: FlaskClient) -> int:
    return cliente.post(
        "/api/sesion/renovar", headers=cabecera_csrf(cliente, "csrf_refresh_token")
    ).status_code


def cerrar(cliente: FlaskClient) -> int:
    return cliente.delete(
        "/api/sesion", headers=cabecera_csrf(cliente, "csrf_refresh_token")
    ).status_code


def codigo_de_error(cliente: FlaskClient) -> str:
    """Consulta la sesión y devuelve el código de error de la respuesta."""
    respuesta = cliente.get("/api/sesion")
    assert respuesta.status_code == 401
    codigo: str = respuesta.get_json()["error"]["codigo"]
    return codigo


# --- Consultar ---


def test_consultar_devuelve_quien_esta_en_sesion(cliente_en_sesion: FlaskClient) -> None:
    respuesta = cliente_en_sesion.get("/api/sesion")

    assert respuesta.status_code == 200
    assert respuesta.get_json()["nombre_usuario"] == "ana"


@pytest.mark.usefixtures("bd")
def test_sin_sesion_responde_401_con_nuestro_formato(cliente: FlaskClient) -> None:
    assert cliente.get("/api/sesion").get_json() == {
        "error": {"codigo": "no_autenticado", "mensaje": "Tenés que iniciar sesión."}
    }


@pytest.mark.usefixtures("bd")
def test_un_token_alterado_no_sirve(cliente: FlaskClient) -> None:
    cliente.set_cookie(ACCESO, "esto.no.es-un-token", path="/api/")

    assert codigo_de_error(cliente) == "no_autenticado"


def test_un_token_de_acceso_vencido_pide_renovar(
    app: Flask, cliente_en_sesion: FlaskClient
) -> None:
    with app.app_context():
        vencido = create_access_token(
            identity="1", additional_claims={"sesion": "x"}, expires_delta=timedelta(seconds=-1)
        )
    cliente_en_sesion.set_cookie(ACCESO, vencido, path="/api/")

    assert codigo_de_error(cliente_en_sesion) == "token_vencido"


# --- Renovar ---


def test_renovar_entrega_un_token_de_acceso_nuevo(cliente_en_sesion: FlaskClient) -> None:
    acceso_anterior = leer_cookie(cliente_en_sesion, ACCESO)

    assert renovar(cliente_en_sesion) == 200
    assert leer_cookie(cliente_en_sesion, ACCESO) != acceso_anterior
    assert cliente_en_sesion.get("/api/sesion").status_code == 200


def test_renovar_sin_codigo_csrf_se_rechaza(cliente_en_sesion: FlaskClient) -> None:
    respuesta = cliente_en_sesion.post("/api/sesion/renovar")

    assert respuesta.status_code == 403
    assert respuesta.get_json()["error"]["codigo"] == "csrf_invalido"


def test_renovar_con_el_token_de_acceso_no_sirve(cliente_en_sesion: FlaskClient) -> None:
    # Se manda el token de acceso (con su propio código CSRF) donde va el de renovación:
    # pasa el control de CSRF, pero se rechaza porque no es un token de renovación.
    cliente_en_sesion.set_cookie(
        RENOVACION, leer_cookie(cliente_en_sesion, ACCESO), path="/api/sesion"
    )
    respuesta = cliente_en_sesion.post(
        "/api/sesion/renovar", headers=cabecera_csrf(cliente_en_sesion, "csrf_access_token")
    )

    assert respuesta.status_code == 401


# --- Cerrar ---


def test_cerrar_borra_las_cookies(cliente_en_sesion: FlaskClient) -> None:
    assert cerrar(cliente_en_sesion) == 204

    assert cliente_en_sesion.get_cookie(ACCESO, path="/api/") is None
    assert cliente_en_sesion.get_cookie(RENOVACION, path="/api/sesion") is None


def test_despues_de_cerrar_los_tokens_copiados_no_sirven(cliente_en_sesion: FlaskClient) -> None:
    # Alguien copió los tokens antes de que se cerrara la sesión...
    acceso = leer_cookie(cliente_en_sesion, ACCESO)
    renovacion = leer_cookie(cliente_en_sesion, RENOVACION)
    csrf_renovacion = leer_cookie(cliente_en_sesion, "csrf_refresh_token")
    assert cerrar(cliente_en_sesion) == 204

    # ...y los vuelve a poner después.
    cliente_en_sesion.set_cookie(ACCESO, acceso, path="/api/")
    cliente_en_sesion.set_cookie(RENOVACION, renovacion, path="/api/sesion")
    cliente_en_sesion.set_cookie("csrf_refresh_token", csrf_renovacion)

    assert codigo_de_error(cliente_en_sesion) == "sesion_cerrada"
    assert renovar(cliente_en_sesion) == 401


def test_cerrar_sin_codigo_csrf_se_rechaza(cliente_en_sesion: FlaskClient) -> None:
    assert cliente_en_sesion.delete("/api/sesion").status_code == 403


# --- Desactivar ---


def test_desactivar_al_usuario_corta_su_sesion(cliente_en_sesion: FlaskClient) -> None:
    usuario = usuarios.buscar_por_nombre_usuario("ana")
    assert usuario is not None
    usuario.activo = False
    transaccion.confirmar()

    assert codigo_de_error(cliente_en_sesion) == "sesion_cerrada"
