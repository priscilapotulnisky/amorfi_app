"""Pruebas de los permisos por rol (@requiere_rol), con rutas creadas solo para probar."""

import pytest
from flask.testing import FlaskClient

from amorfi import crear_app
from amorfi.autenticacion import requiere_rol
from amorfi.modelos import Rol
from amorfi.repositorios import transaccion, usuarios
from amorfi.servicios.usuarios import crear_usuario

CONTRASENA = "una contraseña de prueba"
SOLO_ADMINISTRADORES = "/api/solo-administradores"
TODOS_LOS_ROLES = "/api/todos-los-roles"


@pytest.fixture
def cliente(bd: None) -> FlaskClient:
    """Una app aparte, con dos rutas de prueba (no se puede sumar rutas a la compartida)."""
    app = crear_app("pruebas")

    @app.get(SOLO_ADMINISTRADORES)
    @requiere_rol(Rol.ADMINISTRADOR)
    def consultar_solo_administradores() -> dict[str, str]:
        return {"resultado": "ok"}

    @app.post(SOLO_ADMINISTRADORES)
    @requiere_rol(Rol.ADMINISTRADOR)
    def cambiar_solo_administradores() -> dict[str, str]:
        return {"resultado": "ok"}

    @app.get(TODOS_LOS_ROLES)
    @requiere_rol(Rol.ADMINISTRADOR, Rol.EMPLEADO)
    def consultar_todos_los_roles() -> dict[str, str]:
        return {"resultado": "ok"}

    crear_usuario("admin", "Admin", CONTRASENA, Rol.ADMINISTRADOR)
    crear_usuario("empleado", "Empleado", CONTRASENA, Rol.EMPLEADO)
    return app.test_client()


def entrar_como(cliente: FlaskClient, nombre_usuario: str) -> None:
    respuesta = cliente.post(
        "/api/sesion", json={"nombre_usuario": nombre_usuario, "contrasena": CONTRASENA}
    )
    assert respuesta.status_code == 200


def test_el_administrador_puede_entrar(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")

    assert cliente.get(SOLO_ADMINISTRADORES).status_code == 200


def test_el_empleado_no_tiene_permiso(cliente: FlaskClient) -> None:
    entrar_como(cliente, "empleado")

    respuesta = cliente.get(SOLO_ADMINISTRADORES)

    assert respuesta.status_code == 403
    assert respuesta.get_json() == {
        "error": {"codigo": "sin_permiso", "mensaje": "No tenés permiso para hacer esto."}
    }


def test_sin_sesion_pide_iniciarla(cliente: FlaskClient) -> None:
    respuesta = cliente.get(SOLO_ADMINISTRADORES)

    assert respuesta.status_code == 401
    assert respuesta.get_json()["error"]["codigo"] == "no_autenticado"


@pytest.mark.parametrize("nombre_usuario", ["admin", "empleado"])
def test_una_ruta_puede_aceptar_varios_roles(cliente: FlaskClient, nombre_usuario: str) -> None:
    entrar_como(cliente, nombre_usuario)

    assert cliente.get(TODOS_LOS_ROLES).status_code == 200


def test_un_cambio_de_rol_vale_en_el_momento(cliente: FlaskClient) -> None:
    entrar_como(cliente, "empleado")
    assert cliente.get(SOLO_ADMINISTRADORES).status_code == 403

    usuario = usuarios.buscar_por_nombre_usuario("empleado")
    assert usuario is not None
    usuario.rol = Rol.ADMINISTRADOR
    transaccion.confirmar()

    # Mismo token, sin volver a iniciar sesión.
    assert cliente.get(SOLO_ADMINISTRADORES).status_code == 200


def test_un_cambio_exige_el_codigo_csrf(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")
    csrf = cliente.get_cookie("csrf_access_token")
    assert csrf is not None

    assert cliente.post(SOLO_ADMINISTRADORES).status_code == 403
    respuesta = cliente.post(SOLO_ADMINISTRADORES, headers={"X-CSRF-TOKEN": csrf.value})
    assert respuesta.status_code == 200


def test_requiere_al_menos_un_rol() -> None:
    with pytest.raises(ValueError, match="al menos un rol"):
        requiere_rol()
