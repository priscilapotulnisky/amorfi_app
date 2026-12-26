"""Pruebas de las rutas de stock: cargar la producción y ver cuánto hay."""

from typing import Any

import pytest
from ayudantes import CONTRASENA, entrar_como, enviar
from flask.testing import FlaskClient
from werkzeug.test import TestResponse

from amorfi.modelos import Categoria, Rol
from amorfi.repositorios import movimientos_de_stock
from amorfi.servicios.productos import DatosDeProducto, crear_producto, modificar_producto
from amorfi.servicios.usuarios import crear_usuario


@pytest.fixture
def ids(bd: None) -> dict[str, int]:
    """Usuarios y productos con y sin stock (uno desactivado); devuelve los ids."""
    crear_usuario("admin", "Admin", CONTRASENA, Rol.ADMINISTRADOR)
    crear_usuario("empleado", "Empleado", CONTRASENA, Rol.EMPLEADO)

    def crear(nombre: str, categoria: Categoria, precio: int = 2200) -> int:
        return crear_producto(DatosDeProducto(nombre, categoria, precio, precio)).id

    ids = {
        "carne": crear("Carne", Categoria.EMPANADA_COMUN),
        "bondiola": crear("Bondiola", Categoria.EMPANADA_ESPECIAL, 2500),
        "flan": crear("Flan", Categoria.POSTRE, 6000),
        "muzza": crear("Muzzarella", Categoria.PIZZA, 8000),
        "vieja": crear("Vieja", Categoria.EMPANADA_COMUN),
    }
    modificar_producto(ids["vieja"], activo=False)
    return ids


@pytest.fixture
def empleado(cliente: FlaskClient, ids: dict[str, int]) -> FlaskClient:
    entrar_como(cliente, "empleado")
    return cliente


def producir(cliente: FlaskClient, items: Any) -> TestResponse:
    return enviar(cliente, "POST", "/api/produccion", {"items": items})


def cantidades(respuesta: TestResponse) -> dict[str, int]:
    return {s["nombre"]: s["cantidad"] for s in respuesta.get_json()}


# --- Ver ---


def test_el_stock_empieza_en_cero(empleado: FlaskClient) -> None:
    respuesta = empleado.get("/api/stock")

    assert respuesta.status_code == 200
    # Sin pizzas ni productos desactivados.
    assert cantidades(respuesta) == {"Bondiola": 0, "Carne": 0, "Flan": 0}


def test_cada_producto_dice_su_categoria(empleado: FlaskClient, ids: dict[str, int]) -> None:
    carne = next(s for s in empleado.get("/api/stock").get_json() if s["nombre"] == "Carne")

    assert carne == {
        "producto_id": ids["carne"],
        "nombre": "Carne",
        "categoria": "empanada_comun",
        "cantidad": 0,
    }


def test_el_admin_tambien_ve_el_stock(cliente: FlaskClient, ids: dict[str, int]) -> None:
    entrar_como(cliente, "admin")

    assert cliente.get("/api/stock").status_code == 200


def test_sin_sesion_no_se_ve_el_stock(cliente: FlaskClient, ids: dict[str, int]) -> None:
    assert cliente.get("/api/stock").status_code == 401


# --- Cargar producción ---


def test_el_empleado_carga_produccion(empleado: FlaskClient, ids: dict[str, int]) -> None:
    respuesta = producir(
        empleado,
        [
            {"producto_id": ids["carne"], "cantidad": 24},
            {"producto_id": ids["flan"], "cantidad": 6},
        ],
    )

    assert respuesta.status_code == 201
    assert cantidades(respuesta) == {"Bondiola": 0, "Carne": 24, "Flan": 6}
    assert cantidades(empleado.get("/api/stock"))["Carne"] == 24


def test_la_produccion_se_acumula(empleado: FlaskClient, ids: dict[str, int]) -> None:
    producir(empleado, [{"producto_id": ids["carne"], "cantidad": 24}])
    respuesta = producir(empleado, [{"producto_id": ids["carne"], "cantidad": 12}])

    assert cantidades(respuesta)["Carne"] == 36


@pytest.mark.parametrize(
    ("producto", "codigo"),
    [
        ("muzza", "producto_sin_stock"),
        ("vieja", "producto_desactivado"),
    ],
)
def test_productos_que_no_se_pueden_producir(
    empleado: FlaskClient, ids: dict[str, int], producto: str, codigo: str
) -> None:
    respuesta = producir(
        empleado,
        [
            {"producto_id": ids["carne"], "cantidad": 24},
            {"producto_id": ids[producto], "cantidad": 2},
        ],
    )

    assert respuesta.status_code == 400
    assert respuesta.get_json()["error"]["codigo"] == codigo
    assert movimientos_de_stock.stock_por_producto() == {}  # la carne tampoco se cargó


def test_un_producto_que_no_existe(empleado: FlaskClient) -> None:
    respuesta = producir(empleado, [{"producto_id": 99999, "cantidad": 2}])

    assert respuesta.status_code == 400
    assert respuesta.get_json()["error"]["codigo"] == "producto_no_encontrado"


@pytest.mark.parametrize(
    "items",
    [
        [],  # vacía
        [{"producto_id": 1, "cantidad": 0}],
        [{"producto_id": 1, "cantidad": -5}],
        [{"producto_id": 1, "cantidad": 1001}],  # tope contra errores de tipeo
        [{"producto_id": 1, "cantidad": "20"}],  # texto en vez de número
        [{"producto_id": 1}],  # falta la cantidad
        [{"producto_id": 1, "cantidad": 5, "precio": 100}],  # campo de más
    ],
)
def test_datos_invalidos_dan_400(empleado: FlaskClient, items: Any) -> None:
    respuesta = producir(empleado, items)

    assert respuesta.status_code == 400
    assert respuesta.get_json()["error"]["codigo"] == "pedido_invalido"


def test_sin_codigo_csrf_no_se_carga(empleado: FlaskClient, ids: dict[str, int]) -> None:
    respuesta = empleado.post(
        "/api/produccion", json={"items": [{"producto_id": ids["carne"], "cantidad": 5}]}
    )

    assert respuesta.status_code == 403
    assert movimientos_de_stock.stock_por_producto() == {}
