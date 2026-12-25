"""Pruebas de las rutas del catálogo: GET y POST /api/productos."""

from typing import Any

import pytest
from ayudantes import CONTRASENA, entrar_como, enviar
from flask.testing import FlaskClient

from amorfi.modelos import Categoria, Rol
from amorfi.repositorios import transaccion
from amorfi.servicios.productos import DatosDeProducto, crear_producto
from amorfi.servicios.usuarios import crear_usuario

BEBIDA = {
    "nombre": "Coca-Cola 1,5 L",
    "categoria": "otro",
    "precio_efectivo": 4000,
    "precio_transferencia": 4000,
}


@pytest.fixture(autouse=True)
def datos_iniciales(bd: None) -> None:
    crear_usuario("admin", "Admin", CONTRASENA, Rol.ADMINISTRADOR)
    crear_usuario("empleado", "Empleado", CONTRASENA, Rol.EMPLEADO)
    crear_producto(DatosDeProducto("Muzzarella", Categoria.PIZZA, 8000, 8500))
    inactivo = crear_producto(DatosDeProducto("Vieja", Categoria.PIZZA, 1000, 1000))
    inactivo.activo = False
    transaccion.confirmar()


def nombres(cliente: FlaskClient) -> list[str]:
    return [producto["nombre"] for producto in cliente.get("/api/productos").get_json()]


# --- Listar ---


def test_el_administrador_ve_todos_los_productos(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")

    assert nombres(cliente) == ["Muzzarella", "Vieja"]


def test_el_empleado_ve_solo_los_activos(cliente: FlaskClient) -> None:
    entrar_como(cliente, "empleado")

    assert nombres(cliente) == ["Muzzarella"]


def test_cada_producto_trae_sus_datos(cliente: FlaskClient) -> None:
    entrar_como(cliente, "empleado")

    (producto,) = cliente.get("/api/productos").get_json()

    assert producto == {
        "id": producto["id"],
        "nombre": "Muzzarella",
        "descripcion": None,
        "categoria": "pizza",
        "precio_efectivo": 8000,
        "precio_transferencia": 8500,
        "activo": True,
    }


def test_sin_sesion_no_se_ve_el_catalogo(cliente: FlaskClient) -> None:
    assert cliente.get("/api/productos").status_code == 401


# --- Crear ---


def test_el_administrador_crea_un_producto(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")

    respuesta = enviar(cliente, "POST", "/api/productos", BEBIDA)

    assert respuesta.status_code == 201
    assert respuesta.get_json()["nombre"] == "Coca-Cola 1,5 L"
    assert "Coca-Cola 1,5 L" in nombres(cliente)


def test_un_producto_repetido_da_409(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")

    respuesta = enviar(
        cliente, "POST", "/api/productos", {**BEBIDA, "nombre": "muzzarella", "categoria": "pizza"}
    )

    assert respuesta.status_code == 409
    assert respuesta.get_json()["error"]["codigo"] == "producto_repetido"


@pytest.mark.parametrize(
    ("cambios", "campo"),
    [
        ({"precio_efectivo": 0}, "precio_efectivo"),
        ({"precio_efectivo": "4000"}, "precio_efectivo"),
        ({"precio_efectivo": 4000.5}, "precio_efectivo"),
        ({"precio_transferencia": 100_000_000}, "precio_transferencia"),
        ({"categoria": "bebida"}, "categoria"),
        ({"nombre": "  "}, "nombre"),
        ({"activo": False}, "activo"),
    ],
    ids=["cero", "texto", "con_decimales", "enorme", "categoria", "nombre_vacio", "de_mas"],
)
def test_rechaza_datos_invalidos(cliente: FlaskClient, cambios: dict[str, Any], campo: str) -> None:
    entrar_como(cliente, "admin")

    respuesta = enviar(cliente, "POST", "/api/productos", {**BEBIDA, **cambios})

    assert respuesta.status_code == 400
    assert respuesta.get_json()["error"]["campos"] == [campo]


def test_un_empleado_no_puede_crear_productos(cliente: FlaskClient) -> None:
    entrar_como(cliente, "empleado")

    assert enviar(cliente, "POST", "/api/productos", BEBIDA).status_code == 403
