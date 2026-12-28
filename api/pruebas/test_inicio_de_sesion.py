"""Pruebas del inicio de sesión: POST /api/sesion."""

import pytest
from flask.testing import FlaskClient
from werkzeug.test import TestResponse

from amorfi.modelos import Rol
from amorfi.repositorios import transaccion, usuarios
from amorfi.servicios.usuarios import crear_usuario

CONTRASENA = "una contraseña de prueba"
CREDENCIALES_INVALIDAS = {
    "error": {"codigo": "credenciales_invalidas", "mensaje": "Usuario o contraseña incorrectos."}
}


@pytest.fixture(autouse=True)
def usuario_ana(bd: None) -> None:
    # Depende de "bd" para que la base esté lista antes de crear el usuario.
    crear_usuario("ana", "Ana López", CONTRASENA, Rol.ADMINISTRADOR)


def iniciar_sesion(cliente: FlaskClient, nombre_usuario: str, contrasena: str) -> TestResponse:
    return cliente.post(
        "/api/sesion", json={"nombre_usuario": nombre_usuario, "contrasena": contrasena}
    )


def cookies_enviadas(respuesta: TestResponse) -> dict[str, str]:
    """Las cookies que la respuesta le pide guardar al navegador: nombre -> cabecera entera."""
    return {
        cabecera.split("=", 1)[0]: cabecera for cabecera in respuesta.headers.getlist("Set-Cookie")
    }


def test_con_datos_correctos_devuelve_el_usuario(cliente: FlaskClient) -> None:
    respuesta = iniciar_sesion(cliente, "ana", CONTRASENA)

    assert respuesta.status_code == 200
    datos = respuesta.get_json()
    assert datos["nombre_usuario"] == "ana"
    assert datos["nombre"] == "Ana López"
    assert datos["rol"] == "administrador"
    assert "hash_contrasena" not in datos


def test_deja_los_tokens_en_cookies_protegidas(cliente: FlaskClient) -> None:
    cookies = cookies_enviadas(iniciar_sesion(cliente, "ana", CONTRASENA))

    for nombre in ("access_token_cookie", "refresh_token_cookie"):
        assert "HttpOnly" in cookies[nombre]
        assert "Secure" in cookies[nombre]
        assert "SameSite=Strict" in cookies[nombre]
    assert "Path=/api/;" in cookies["access_token_cookie"]
    assert "Path=/api/sesion;" in cookies["refresh_token_cookie"]
    # Los códigos CSRF, en cambio, los tiene que poder leer el front.
    assert "HttpOnly" not in cookies["csrf_access_token"]
    assert "HttpOnly" not in cookies["csrf_refresh_token"]


def test_acepta_el_nombre_con_mayusculas_y_espacios(cliente: FlaskClient) -> None:
    assert iniciar_sesion(cliente, "  Ana ", CONTRASENA).status_code == 200


@pytest.mark.parametrize(
    ("nombre_usuario", "contrasena"),
    [("ana", "contraseña equivocada"), ("nadie", CONTRASENA)],
    ids=["contrasena_incorrecta", "usuario_inexistente"],
)
def test_si_falla_responde_siempre_lo_mismo(
    cliente: FlaskClient, nombre_usuario: str, contrasena: str
) -> None:
    respuesta = iniciar_sesion(cliente, nombre_usuario, contrasena)

    assert respuesta.status_code == 401
    assert respuesta.get_json() == CREDENCIALES_INVALIDAS
    assert cookies_enviadas(respuesta) == {}


def test_un_usuario_desactivado_no_puede_entrar(cliente: FlaskClient) -> None:
    usuario = usuarios.buscar_por_nombre_usuario("ana")
    assert usuario is not None
    usuario.activo = False
    transaccion.confirmar()

    respuesta = iniciar_sesion(cliente, "ana", CONTRASENA)

    assert respuesta.status_code == 401
    assert respuesta.get_json() == CREDENCIALES_INVALIDAS


@pytest.mark.parametrize(
    ("cuerpo", "campos"),
    [
        ({"nombre_usuario": "ana"}, ["contrasena"]),
        ({"nombre_usuario": "", "contrasena": CONTRASENA}, ["nombre_usuario"]),
        ({"nombre_usuario": "ana", "contrasena": "x" * 129}, ["contrasena"]),
        ({"nombre_usuario": "ana", "contrasena": CONTRASENA, "rol": "x"}, ["rol"]),
        (["no", "es", "un", "objeto"], ["cuerpo"]),
    ],
    ids=["falta_un_campo", "campo_vacio", "contrasena_enorme", "campo_de_mas", "no_es_objeto"],
)
def test_rechaza_datos_invalidos(cliente: FlaskClient, cuerpo: object, campos: list[str]) -> None:
    respuesta = cliente.post("/api/sesion", json=cuerpo)

    assert respuesta.status_code == 400
    assert respuesta.get_json()["error"]["campos"] == campos


def test_rechaza_un_cuerpo_que_no_es_json(cliente: FlaskClient) -> None:
    respuesta = cliente.post("/api/sesion", data="hola", content_type="text/plain")

    assert respuesta.status_code == 400
    assert respuesta.get_json()["error"]["campos"] == ["cuerpo"]


# --- Límite de intentos ---


def test_despues_de_5_intentos_fallidos_bloquea(cliente: FlaskClient) -> None:
    for _ in range(5):
        assert iniciar_sesion(cliente, "ana", "contraseña equivocada").status_code == 401

    respuesta = iniciar_sesion(cliente, "ana", "contraseña equivocada")

    assert respuesta.status_code == 429
    assert respuesta.get_json()["error"]["codigo"] == "demasiados_intentos"
    assert "Retry-After" in respuesta.headers


def test_bloqueado_no_entra_ni_con_la_contrasena_correcta(cliente: FlaskClient) -> None:
    # Si no, alguien podría seguir probando y darse cuenta cuando acierta.
    for _ in range(5):
        iniciar_sesion(cliente, "ana", "contraseña equivocada")

    assert iniciar_sesion(cliente, "ana", CONTRASENA).status_code == 429


def test_entrar_bien_no_gasta_intentos(cliente: FlaskClient) -> None:
    for _ in range(10):
        assert iniciar_sesion(cliente, "ana", CONTRASENA).status_code == 200


# --- Registro de intentos fallidos ---


def test_un_login_fallido_queda_en_los_logs_sin_la_contrasena(
    cliente: FlaskClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level("WARNING")

    cliente.post(
        "/api/sesion",
        json={"nombre_usuario": "ana", "contrasena": "contraseña equivocada"},
        headers={"X-Forwarded-For": "200.1.2.3, 104.22.17.40", "CF-Connecting-IP": "200.1.2.3"},
    )

    mensajes = [registro.getMessage() for registro in caplog.records]
    assert len(mensajes) == 1
    assert "Login fallido para 'ana'" in mensajes[0]
    assert "X-Forwarded-For: '200.1.2.3, 104.22.17.40'" in mensajes[0]
    assert "CF-Connecting-IP: '200.1.2.3'" in mensajes[0]
    assert "contraseña equivocada" not in mensajes[0]


def test_entrar_bien_no_deja_nada_en_los_logs(
    cliente: FlaskClient, caplog: pytest.LogCaptureFixture
) -> None:
    caplog.set_level("WARNING")

    iniciar_sesion(cliente, "ana", CONTRASENA)

    assert caplog.records == []
