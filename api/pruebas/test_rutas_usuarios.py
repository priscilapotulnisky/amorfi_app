"""Pruebas de la administración de usuarios: GET y POST /api/usuarios."""

from typing import Any

import pytest
from flask.testing import FlaskClient
from werkzeug.test import TestResponse

from amorfi.modelos import Rol
from amorfi.servicios.usuarios import crear_usuario

CONTRASENA = "una contraseña de prueba"
USUARIO_NUEVO = {
    "nombre_usuario": "Juan.Perez",
    "nombre": "Juan Pérez",
    "contrasena": "otra contraseña de prueba",
    "rol": "empleado",
}


@pytest.fixture(autouse=True)
def usuarios_iniciales(bd: None) -> None:
    crear_usuario("admin", "Admin", CONTRASENA, Rol.ADMINISTRADOR)
    crear_usuario("empleado", "Empleado", CONTRASENA, Rol.EMPLEADO)


def entrar_como(cliente: FlaskClient, nombre_usuario: str, contrasena: str = CONTRASENA) -> int:
    respuesta = cliente.post(
        "/api/sesion", json={"nombre_usuario": nombre_usuario, "contrasena": contrasena}
    )
    return respuesta.status_code


def crear(cliente: FlaskClient, datos: Any) -> TestResponse:
    """Crea un usuario como lo haría el front: con el código CSRF en la cabecera."""
    csrf = cliente.get_cookie("csrf_access_token")
    cabeceras = {"X-CSRF-TOKEN": csrf.value} if csrf else {}
    return cliente.post("/api/usuarios", json=datos, headers=cabeceras)


# --- Listar ---


def test_el_administrador_ve_todos_los_usuarios(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")

    respuesta = cliente.get("/api/usuarios")

    assert respuesta.status_code == 200
    lista = respuesta.get_json()
    assert [u["nombre_usuario"] for u in lista] == ["admin", "empleado"]
    assert set(lista[0]) == {"id", "nombre_usuario", "nombre", "rol", "activo", "creado_en"}


def test_un_empleado_no_puede_ver_los_usuarios(cliente: FlaskClient) -> None:
    entrar_como(cliente, "empleado")

    assert cliente.get("/api/usuarios").status_code == 403


def test_sin_sesion_no_se_puede_ver_los_usuarios(cliente: FlaskClient) -> None:
    assert cliente.get("/api/usuarios").status_code == 401


# --- Crear ---


def test_el_administrador_crea_un_usuario(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")

    respuesta = crear(cliente, USUARIO_NUEVO)

    assert respuesta.status_code == 201
    datos = respuesta.get_json()
    assert datos["nombre_usuario"] == "juan.perez"
    assert datos["rol"] == "empleado"
    assert datos["activo"] is True
    assert "contrasena" not in datos
    assert "hash_contrasena" not in datos


def test_el_usuario_creado_puede_iniciar_sesion(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")
    crear(cliente, USUARIO_NUEVO)

    assert entrar_como(cliente, "juan.perez", USUARIO_NUEVO["contrasena"]) == 200


def test_los_espacios_de_la_contrasena_se_respetan(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")
    contrasena = "  pizza de muzza  "
    crear(cliente, {**USUARIO_NUEVO, "contrasena": contrasena})

    assert entrar_como(cliente, "juan.perez", contrasena) == 200
    assert entrar_como(cliente, "juan.perez", contrasena.strip()) == 401


def test_un_nombre_usuario_repetido_da_409(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")

    respuesta = crear(cliente, {**USUARIO_NUEVO, "nombre_usuario": "EMPLEADO"})

    assert respuesta.status_code == 409
    assert respuesta.get_json()["error"]["codigo"] == "nombre_usuario_en_uso"


@pytest.mark.parametrize(
    ("cambios", "campo"),
    [
        ({"contrasena": "corta"}, "contrasena"),
        ({"rol": "dueño"}, "rol"),
        ({"nombre_usuario": "juan perez"}, "nombre_usuario"),
        ({"nombre": "   "}, "nombre"),
        ({"activo": False}, "activo"),
    ],
    ids=["contrasena_corta", "rol_inexistente", "nombre_con_espacios", "nombre_vacio", "de_mas"],
)
def test_rechaza_datos_invalidos(cliente: FlaskClient, cambios: dict[str, Any], campo: str) -> None:
    entrar_como(cliente, "admin")

    respuesta = crear(cliente, {**USUARIO_NUEVO, **cambios})

    assert respuesta.status_code == 400
    assert respuesta.get_json()["error"]["campos"] == [campo]


def test_un_empleado_no_puede_crear_usuarios(cliente: FlaskClient) -> None:
    entrar_como(cliente, "empleado")

    assert crear(cliente, USUARIO_NUEVO).status_code == 403


def test_crear_sin_codigo_csrf_se_rechaza(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")

    respuesta = cliente.post("/api/usuarios", json=USUARIO_NUEVO)

    assert respuesta.status_code == 403
    assert respuesta.get_json()["error"]["codigo"] == "csrf_invalido"
