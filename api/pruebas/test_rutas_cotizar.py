"""Pruebas de la cotización: cuánto sale un pedido, sin guardar nada.

Usa la carta y las promos reales (los JSON). A propósito no hay caja abierta ni stock:
cotizar no los necesita (se controlan al registrar la venta).
"""

from typing import Any

import pytest
from ayudantes import CONTRASENA, entrar_como, enviar
from flask.testing import FlaskClient
from werkzeug.test import TestResponse

from amorfi.datos_iniciales import leer_carta, leer_promos
from amorfi.modelos import Categoria, Rol
from amorfi.repositorios import productos, ventas
from amorfi.servicios.catalogo_de_promos import cargar_promos
from amorfi.servicios.productos import cargar_carta
from amorfi.servicios.usuarios import crear_usuario


@pytest.fixture
def empleado(bd: None, cliente: FlaskClient) -> FlaskClient:
    """La carta y las promos reales, y un cliente con la sesión del empleado iniciada."""
    cargar_carta(leer_carta())
    cargar_promos(leer_promos())
    crear_usuario("empleado", "Empleado", CONTRASENA, Rol.EMPLEADO)
    entrar_como(cliente, "empleado")
    return cliente


def id_de(nombre: str, categoria: Categoria = Categoria.PIZZA) -> int:
    producto = productos.buscar_por_nombre(categoria, nombre)
    assert producto is not None
    return producto.id


def producto(nombre: str, cantidad: int = 1, categoria: Categoria = Categoria.PIZZA) -> Any:
    item = {"tipo": "producto", "producto_id": id_de(nombre, categoria), "cantidad": cantidad}
    if categoria is Categoria.PIZZA:
        item["forma"] = "piedra"  # las pizzas dicen si son a la piedra o al molde
    return item


def cotizar(cliente: FlaskClient, items: list[Any], **cambios: Any) -> TestResponse:
    pedido = {"medio_de_precios": "efectivo", "items": items, **cambios}
    return enviar(cliente, "POST", "/api/ventas/cotizar", pedido)


def test_cotiza_con_las_promos_aplicadas(empleado: FlaskClient) -> None:
    respuesta = cotizar(empleado, [producto("Muzzarella", 2), producto("Especial")])

    assert respuesta.status_code == 200
    datos = respuesta.get_json()
    assert (datos["subtotal"], datos["descuento_promos"], datos["total"]) == (25000, 2500, 22500)
    assert [(p["nombre"], p["veces"], p["ahorro"]) for p in datos["promos_aplicadas"]] == [
        ("Promo 1", 1, 2500)
    ]
    assert [(i["nombre"], i["cantidad"], i["subtotal"]) for i in datos["items"]] == [
        ("Muzzarella", 2, 16000),
        ("Especial", 1, 9000),
    ]


def test_el_descuento_manual_va_despues_de_las_promos(empleado: FlaskClient) -> None:
    datos = cotizar(
        empleado, [producto("Muzzarella", 2), producto("Especial")], descuento=500
    ).get_json()

    assert (datos["descuento_promos"], datos["descuento"], datos["total"]) == (2500, 500, 22000)


def test_por_transferencia_usa_esos_precios_y_no_hay_docena(empleado: FlaskClient) -> None:
    carne = producto("Carne", 12, Categoria.EMPANADA_COMUN)

    efectivo = cotizar(empleado, [carne]).get_json()
    transferencia = cotizar(empleado, [carne], medio_de_precios="transferencia").get_json()

    assert (efectivo["total"], [p["nombre"] for p in efectivo["promos_aplicadas"]]) == (
        25000,
        ["Docena"],
    )
    assert (transferencia["total"], transferencia["promos_aplicadas"]) == (12 * 2200, [])


def test_con_credito_cotiza_con_el_recargo(empleado: FlaskClient) -> None:
    datos = cotizar(
        empleado, [producto("Muzzarella", 2), producto("Especial")], medio_de_precios="credito"
    ).get_json()

    # Promo 1 por transferencia ($23500) + 10%.
    assert (datos["medio_de_precios"], datos["total"]) == ("credito", 25850)


def test_miti_miti_e_item_libre(empleado: FlaskClient) -> None:
    items = [
        {
            "tipo": "miti_miti",
            "producto_id": id_de("Muzzarella"),
            "segundo_producto_id": id_de("Especial"),
            "forma": "piedra",
        },
        {"tipo": "libre", "nombre": "Baño", "precio": 500},
    ]

    datos = cotizar(empleado, items).get_json()

    # Miti: (8000 + 9000) / 2 = 8500 (ya es múltiplo de 500); más el baño.
    assert [i["nombre"] for i in datos["items"]] == ["Miti miti: Muzzarella / Especial", "Baño"]
    assert datos["total"] == 9000


def test_no_guarda_nada_ni_necesita_caja(empleado: FlaskClient) -> None:
    respuesta = cotizar(empleado, [producto("Muzzarella")])

    assert respuesta.status_code == 200
    _, cantidad = ventas.listar(None, None, None, True, 0, 10)
    assert cantidad == 0


def test_un_descuento_mayor_que_lo_que_queda_da_400(empleado: FlaskClient) -> None:
    respuesta = cotizar(empleado, [producto("Muzzarella")], descuento=9000)

    assert respuesta.status_code == 400
    assert respuesta.get_json()["error"]["codigo"] == "descuento_invalido"


def test_un_producto_que_no_existe_da_400(empleado: FlaskClient) -> None:
    respuesta = cotizar(empleado, [{"tipo": "producto", "producto_id": 999_999}])

    assert respuesta.status_code == 400
    assert respuesta.get_json()["error"]["codigo"] == "producto_no_disponible"


def test_rechaza_datos_mal_formados(empleado: FlaskClient) -> None:
    respuesta = cotizar(empleado, [])

    assert respuesta.status_code == 400
    assert respuesta.get_json()["error"]["codigo"] == "pedido_invalido"


def test_sin_sesion_no_se_puede_cotizar(bd: None, cliente: FlaskClient) -> None:
    pedido = {
        "medio_de_precios": "efectivo",
        "items": [{"tipo": "libre", "nombre": "x", "precio": 1}],
    }

    respuesta = cliente.post("/api/ventas/cotizar", json=pedido)

    assert respuesta.status_code == 401
