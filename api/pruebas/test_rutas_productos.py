"""Pruebas de las rutas del catálogo: GET y POST /api/productos."""

from typing import Any

import pytest
from ayudantes import CONTRASENA, entrar_como, enviar
from flask.testing import FlaskClient
from werkzeug.test import TestResponse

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


# --- Modificar ---


def id_de(cliente: FlaskClient, nombre: str) -> int:
    lista = cliente.get("/api/productos").get_json()
    identificador: int = next(p["id"] for p in lista if p["nombre"] == nombre)
    return identificador


def modificar(cliente: FlaskClient, id_producto: int, datos: Any) -> TestResponse:
    return enviar(cliente, "PATCH", f"/api/productos/{id_producto}", datos)


def test_modificar_cambia_solo_lo_que_se_manda(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")

    respuesta = modificar(cliente, id_de(cliente, "Muzzarella"), {"precio_efectivo": 9000})

    assert respuesta.status_code == 200
    datos = respuesta.get_json()
    assert datos["precio_efectivo"] == 9000
    assert datos["precio_transferencia"] == 8500
    assert datos["nombre"] == "Muzzarella"


def test_poner_y_borrar_la_descripcion(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")
    id_muzza = id_de(cliente, "Muzzarella")

    assert modificar(cliente, id_muzza, {"descripcion": "salsa"}).get_json()["descripcion"] == (
        "salsa"
    )
    assert modificar(cliente, id_muzza, {"descripcion": ""}).get_json()["descripcion"] is None


def test_un_producto_desactivado_no_lo_ve_el_empleado(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")
    modificar(cliente, id_de(cliente, "Muzzarella"), {"activo": False})

    entrar_como(cliente, "empleado")

    assert nombres(cliente) == []


def test_un_nombre_que_ya_usa_otro_producto_da_409(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")

    respuesta = modificar(cliente, id_de(cliente, "Muzzarella"), {"nombre": "VIEJA"})

    assert respuesta.status_code == 409
    assert respuesta.get_json()["error"]["codigo"] == "producto_repetido"


def test_se_puede_cambiar_solo_las_mayusculas_del_nombre(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")

    respuesta = modificar(cliente, id_de(cliente, "Muzzarella"), {"nombre": "MUZZARELLA"})

    assert respuesta.status_code == 200


@pytest.mark.parametrize(
    "datos",
    [{}, {"categoria": "bebida"}, {"precio_efectivo": 0}],
    ids=["sin_cambios", "categoria", "precio_cero"],
)
def test_modificar_rechaza_datos_invalidos(cliente: FlaskClient, datos: dict[str, Any]) -> None:
    entrar_como(cliente, "admin")

    assert modificar(cliente, id_de(cliente, "Muzzarella"), datos).status_code == 400


def test_cambiar_la_categoria_y_el_precio_juntos(cliente: FlaskClient) -> None:
    atun = crear_producto(DatosDeProducto("Atún", Categoria.EMPANADA_COMUN, 2200, 2200))
    entrar_como(cliente, "admin")

    respuesta = modificar(
        cliente,
        atun.id,
        {"categoria": "empanada_especial", "precio_efectivo": 2500, "precio_transferencia": 2500},
    )

    assert respuesta.status_code == 200
    datos = respuesta.get_json()
    assert (datos["id"], datos["nombre"]) == (atun.id, "Atún")
    assert datos["categoria"] == "empanada_especial"
    assert (datos["precio_efectivo"], datos["precio_transferencia"]) == (2500, 2500)


@pytest.mark.parametrize(
    ("actual", "nueva"),
    [("pizza", "postre"), ("postre", "pizza"), ("otro", "postre"), ("postre", "otro")],
)
def test_las_pizzas_y_otro_no_cambian_de_categoria(
    cliente: FlaskClient, actual: str, nueva: str
) -> None:
    producto = crear_producto(DatosDeProducto("Prueba", Categoria(actual), 3000, 3000))
    entrar_como(cliente, "admin")

    respuesta = modificar(cliente, producto.id, {"categoria": nueva})

    assert respuesta.status_code == 409
    assert respuesta.get_json()["error"]["codigo"] == "cambio_de_categoria_invalido"


def test_mandar_la_misma_categoria_no_molesta(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")

    respuesta = modificar(cliente, id_de(cliente, "Muzzarella"), {"categoria": "pizza"})

    assert respuesta.status_code == 200


def test_no_pasa_a_una_categoria_donde_ya_esta_ese_nombre(cliente: FlaskClient) -> None:
    comun = crear_producto(DatosDeProducto("Atún", Categoria.EMPANADA_COMUN, 2200, 2200))
    crear_producto(DatosDeProducto("ATÚN", Categoria.EMPANADA_ESPECIAL, 2500, 2500))
    entrar_como(cliente, "admin")

    respuesta = modificar(cliente, comun.id, {"categoria": "empanada_especial"})

    assert respuesta.status_code == 409
    assert respuesta.get_json()["error"]["codigo"] == "producto_repetido"


def test_modificar_un_producto_que_no_existe_da_404(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")

    respuesta = modificar(cliente, 999_999, {"activo": False})

    assert respuesta.status_code == 404
    assert respuesta.get_json()["error"]["codigo"] == "producto_no_encontrado"


def test_un_empleado_no_puede_modificar_productos(cliente: FlaskClient) -> None:
    entrar_como(cliente, "empleado")
    id_muzza = id_de(cliente, "Muzzarella")

    assert modificar(cliente, id_muzza, {"precio_efectivo": 1}).status_code == 403


# --- Precios por categoría ---


def cambiar_precios(cliente: FlaskClient, datos: Any) -> TestResponse:
    return enviar(cliente, "PATCH", "/api/productos/precios", datos)


def test_cambiar_los_precios_de_una_categoria(cliente: FlaskClient) -> None:
    crear_producto(DatosDeProducto("Carne", Categoria.EMPANADA_COMUN, 2200, 2200))
    crear_producto(DatosDeProducto("Pollo", Categoria.EMPANADA_COMUN, 2200, 2200))
    entrar_como(cliente, "admin")

    respuesta = cambiar_precios(
        cliente,
        {"categoria": "empanada_comun", "precio_efectivo": 2400, "precio_transferencia": 2500},
    )

    assert respuesta.status_code == 200
    assert respuesta.get_json() == {"categoria": "empanada_comun", "productos_actualizados": 2}
    precios = {
        p["nombre"]: (p["precio_efectivo"], p["precio_transferencia"])
        for p in cliente.get("/api/productos").get_json()
    }
    assert precios == {
        "Carne": (2400, 2500),
        "Pollo": (2400, 2500),
        # Las otras categorías y los inactivos no se tocan.
        "Muzzarella": (8000, 8500),
        "Vieja": (1000, 1000),
    }


def test_los_productos_inactivos_no_cambian_de_precio(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")

    respuesta = cambiar_precios(
        cliente, {"categoria": "pizza", "precio_efectivo": 9000, "precio_transferencia": 9500}
    )

    assert respuesta.get_json()["productos_actualizados"] == 1


def test_cambiar_precios_rechaza_un_precio_invalido(cliente: FlaskClient) -> None:
    entrar_como(cliente, "admin")

    respuesta = cambiar_precios(
        cliente, {"categoria": "pizza", "precio_efectivo": 0, "precio_transferencia": 9500}
    )

    assert respuesta.status_code == 400
    assert respuesta.get_json()["error"]["campos"] == ["precio_efectivo"]


def test_un_empleado_no_puede_cambiar_precios(cliente: FlaskClient) -> None:
    entrar_como(cliente, "empleado")

    respuesta = cambiar_precios(
        cliente, {"categoria": "pizza", "precio_efectivo": 1, "precio_transferencia": 1}
    )

    assert respuesta.status_code == 403
