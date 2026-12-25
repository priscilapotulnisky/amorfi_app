"""Pruebas de la administración de usuarios: GET y POST /api/usuarios."""

from typing import Any

import pytest
from flask import Flask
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


# --- Modificar ---


def id_de(cliente: FlaskClient, nombre_usuario: str) -> int:
    """El id de un usuario, buscado en la lista (como lo haría el front)."""
    lista = cliente.get("/api/usuarios").get_json()
    identificador: int = next(u["id"] for u in lista if u["nombre_usuario"] == nombre_usuario)
    return identificador


def con_csrf(cliente: FlaskClient) -> dict[str, str]:
    csrf = cliente.get_cookie("csrf_access_token")
    return {"X-CSRF-TOKEN": csrf.value} if csrf else {}


def modificar(cliente: FlaskClient, id_usuario: int, datos: Any) -> TestResponse:
    return cliente.patch(f"/api/usuarios/{id_usuario}", json=datos, headers=con_csrf(cliente))


def cambiar_contrasena(cliente: FlaskClient, id_usuario: int, contrasena: str) -> TestResponse:
    return cliente.put(
        f"/api/usuarios/{id_usuario}/contrasena",
        json={"contrasena": contrasena},
        headers=con_csrf(cliente),
    )


def test_modificar_cambia_solo_lo_que_se_manda(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")

    respuesta = modificar(cliente, id_de(cliente, "empleado"), {"rol": "administrador"})

    assert respuesta.status_code == 200
    datos = respuesta.get_json()
    assert datos["rol"] == "administrador"
    assert datos["nombre"] == "Empleado"
    assert datos["activo"] is True


def test_un_usuario_desactivado_no_puede_entrar(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")

    assert modificar(cliente, id_de(cliente, "empleado"), {"activo": False}).status_code == 200
    assert entrar_como(cliente, "empleado") == 401


def test_el_administrador_puede_cambiarse_el_nombre(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")

    respuesta = modificar(cliente, id_de(cliente, "admin"), {"nombre": "Nuevo nombre"})

    assert respuesta.status_code == 200


@pytest.mark.parametrize(
    "cambio", [{"activo": False}, {"rol": "empleado"}], ids=["desactivarse", "sacarse_el_rol"]
)
def test_el_administrador_no_puede_quitarse_permisos(
    cliente: FlaskClient, cambio: dict[str, Any]
) -> None:
    entrar_como(cliente, "admin")

    respuesta = modificar(cliente, id_de(cliente, "admin"), cambio)

    assert respuesta.status_code == 409
    assert respuesta.get_json()["error"]["codigo"] == "no_puede_quitarse_permisos"


def test_modificar_sin_cambios_se_rechaza(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")

    assert modificar(cliente, id_de(cliente, "empleado"), {}).status_code == 400


def test_modificar_un_usuario_que_no_existe_da_404(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")

    respuesta = modificar(cliente, 999_999, {"nombre": "Nadie"})

    assert respuesta.status_code == 404
    assert respuesta.get_json()["error"]["codigo"] == "usuario_no_encontrado"


def test_un_empleado_no_puede_modificar_usuarios(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")
    id_admin = id_de(cliente, "admin")
    entrar_como(cliente, "empleado")

    assert modificar(cliente, id_admin, {"activo": False}).status_code == 403


# --- Cambiar la contraseña ---


def test_cambiar_la_contrasena(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")
    nueva = "contraseña nueva de prueba"

    assert cambiar_contrasena(cliente, id_de(cliente, "empleado"), nueva).status_code == 204
    assert entrar_como(cliente, "empleado") == 401
    assert entrar_como(cliente, "empleado", nueva) == 200


def test_cambiar_la_contrasena_corta_las_sesiones_abiertas(
    app: Flask, cliente: FlaskClient
) -> None:
    # El empleado entra desde otro "navegador"...
    cliente_empleado = app.test_client()
    entrar_como(cliente_empleado, "empleado")
    assert cliente_empleado.get("/api/sesion").status_code == 200

    # ...el administrador le cambia la contraseña...
    entrar_como(cliente, "admin")
    cambiar_contrasena(cliente, id_de(cliente, "empleado"), "contraseña nueva de prueba")

    # ...y su sesión deja de servir, incluso para renovarla.
    respuesta = cliente_empleado.get("/api/sesion")
    assert respuesta.status_code == 401
    assert respuesta.get_json()["error"]["codigo"] == "sesion_cerrada"
    csrf = cliente_empleado.get_cookie("csrf_refresh_token")
    assert csrf is not None
    renovar = cliente_empleado.post("/api/sesion/renovar", headers={"X-CSRF-TOKEN": csrf.value})
    assert renovar.status_code == 401


def test_una_contrasena_nueva_corta_se_rechaza(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")

    respuesta = cambiar_contrasena(cliente, id_de(cliente, "empleado"), "corta")

    assert respuesta.status_code == 400
    assert respuesta.get_json()["error"]["campos"] == ["contrasena"]


def test_cambiar_la_contrasena_de_un_usuario_que_no_existe_da_404(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")

    assert cambiar_contrasena(cliente, 999_999, "contraseña nueva de prueba").status_code == 404
