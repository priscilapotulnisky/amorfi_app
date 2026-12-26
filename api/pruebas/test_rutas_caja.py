"""Pruebas de las rutas de caja y gastos."""

from typing import Any

import pytest
from ayudantes import CONTRASENA, entrar_como, enviar
from flask.testing import FlaskClient
from werkzeug.test import TestResponse

from amorfi.modelos import Categoria, Rol
from amorfi.servicios.productos import DatosDeProducto, crear_producto
from amorfi.servicios.usuarios import crear_usuario


@pytest.fixture
def muzza(bd: None) -> int:
    """Usuarios y una pizza; devuelve el id de la pizza."""
    crear_usuario("admin", "Admin", CONTRASENA, Rol.ADMINISTRADOR)
    crear_usuario("empleado", "Empleado", CONTRASENA, Rol.EMPLEADO)
    return crear_producto(DatosDeProducto("Muzzarella", Categoria.PIZZA, 8000, 8500)).id


@pytest.fixture
def empleado(cliente: FlaskClient, muzza: int) -> FlaskClient:
    entrar_como(cliente, "empleado")
    return cliente


def abrir(cliente: FlaskClient, efectivo: int = 50000, mp: int = 120000) -> TestResponse:
    datos = {"efectivo_inicial": efectivo, "transferencia_inicial": mp}
    return enviar(cliente, "POST", "/api/caja", datos)


def gasto(cliente: FlaskClient, **cambios: Any) -> TestResponse:
    datos = {"descripcion": "Hielo", "monto": 3000, "medio": "efectivo", **cambios}
    return enviar(cliente, "POST", "/api/gastos", datos)


def vender_muzza(cliente: FlaskClient, muzza: int) -> TestResponse:
    """Una muzzarella con precios de transferencia, pagada mitad y mitad."""
    return enviar(
        cliente,
        "POST",
        "/api/ventas",
        {
            "medio_de_precios": "transferencia",
            "items": [{"tipo": "producto", "producto_id": muzza, "forma": "piedra"}],
            "pagado_efectivo": 4000,
            "pagado_transferencia": 4500,
        },
    )


# --- Abrir y ver ---


def test_el_empleado_abre_la_caja(empleado: FlaskClient) -> None:
    respuesta = abrir(empleado)

    assert respuesta.status_code == 201
    datos = respuesta.get_json()
    assert datos["abierta"] is True
    assert (datos["efectivo_inicial"], datos["transferencia_inicial"]) == (50000, 120000)
    assert (datos["efectivo_esperado"], datos["transferencia_esperada"]) == (50000, 120000)
    assert datos["gastos"] == [] and datos["cantidad_de_ventas"] == 0


def test_no_se_abren_dos_cajas(empleado: FlaskClient) -> None:
    abrir(empleado)

    respuesta = abrir(empleado)

    assert respuesta.status_code == 409
    assert respuesta.get_json()["error"]["codigo"] == "caja_ya_abierta"


def test_sin_caja_abierta_da_404(empleado: FlaskClient) -> None:
    respuesta = empleado.get("/api/caja")

    assert respuesta.status_code == 404
    assert respuesta.get_json()["error"]["codigo"] == "no_hay_caja_abierta"


def test_la_caja_de_la_jornada(empleado: FlaskClient, muzza: int) -> None:
    abrir(empleado)
    vender_muzza(empleado, muzza)
    gasto(empleado)
    gasto(empleado, descripcion="Proveedor", monto=20000, medio="transferencia")

    datos = empleado.get("/api/caja").get_json()

    assert datos["cantidad_de_ventas"] == 1
    assert (datos["ventas_efectivo"], datos["ventas_transferencia"]) == (4000, 4500)
    assert datos["ventas_credito"] == 0
    assert datos["total_vendido"] == 8500
    assert (datos["gastos_efectivo"], datos["gastos_transferencia"]) == (3000, 20000)
    assert datos["efectivo_esperado"] == 50000 + 4000 - 3000
    assert datos["transferencia_esperada"] == 120000 + 4500 - 20000
    assert [g["descripcion"] for g in datos["gastos"]] == ["Hielo", "Proveedor"]


def vender_muzza_con_credito(
    cliente: FlaskClient, muzza: int, efectivo: int, credito: int, medio: str = "credito"
) -> TestResponse:
    """Una muzzarella con precios de crédito ($8500 + 10% = $9350), parte con crédito."""
    return enviar(
        cliente,
        "POST",
        "/api/ventas",
        {
            "medio_de_precios": medio,
            "items": [{"tipo": "producto", "producto_id": muzza, "forma": "piedra"}],
            "pagado_efectivo": efectivo,
            "pagado_transferencia": 0,
            "pagado_credito": credito,
        },
    )


def test_lo_cobrado_con_credito_entra_a_mercado_pago(empleado: FlaskClient, muzza: int) -> None:
    abrir(empleado)
    venta = vender_muzza_con_credito(empleado, muzza, efectivo=4000, credito=5350)
    assert venta.status_code == 201
    assert venta.get_json()["pagado_credito"] == 5350

    datos = empleado.get("/api/caja").get_json()

    assert (datos["ventas_efectivo"], datos["ventas_credito"]) == (4000, 5350)
    assert datos["total_vendido"] == 9350
    assert datos["efectivo_esperado"] == 50000 + 4000
    assert datos["transferencia_esperada"] == 120000 + 5350


def test_credito_sin_precios_de_credito_da_400(empleado: FlaskClient, muzza: int) -> None:
    abrir(empleado)

    respuesta = vender_muzza_con_credito(
        empleado, muzza, efectivo=4000, credito=4500, medio="transferencia"
    )

    assert respuesta.status_code == 400
    assert respuesta.get_json()["error"]["codigo"] == "pago_con_credito_invalido"


def test_la_venta_dice_su_caja(empleado: FlaskClient, muzza: int) -> None:
    id_caja = abrir(empleado).get_json()["id"]

    assert vender_muzza(empleado, muzza).get_json()["caja_id"] == id_caja


@pytest.mark.parametrize(
    "datos",
    [
        {},
        {"efectivo_inicial": -1, "transferencia_inicial": 0},
        {"efectivo_inicial": "50000", "transferencia_inicial": 0},
        {"efectivo_inicial": 50000},
        {"efectivo_inicial": 0, "transferencia_inicial": 0, "nota": "x"},
    ],
)
def test_datos_de_apertura_invalidos(empleado: FlaskClient, datos: Any) -> None:
    respuesta = enviar(empleado, "POST", "/api/caja", datos)

    assert respuesta.status_code == 400
    assert respuesta.get_json()["error"]["codigo"] == "pedido_invalido"


# --- Gastos ---


def test_cargar_un_gasto(empleado: FlaskClient) -> None:
    id_caja = abrir(empleado).get_json()["id"]

    respuesta = gasto(empleado, descripcion="  Hielo  ")

    assert respuesta.status_code == 201
    datos = respuesta.get_json()
    assert (datos["caja_id"], datos["descripcion"], datos["monto"]) == (id_caja, "Hielo", 3000)
    assert datos["medio"] == "efectivo" and datos["anulado"] is False


def test_sin_caja_no_hay_gastos(empleado: FlaskClient) -> None:
    respuesta = gasto(empleado)

    assert respuesta.status_code == 409
    assert respuesta.get_json()["error"]["codigo"] == "no_hay_caja_abierta"


@pytest.mark.parametrize(
    "cambios",
    [
        {"descripcion": "   "},
        {"descripcion": "x" * 201},
        {"monto": 0},
        {"monto": -500},
        {"medio": "cheque"},
    ],
)
def test_datos_de_gasto_invalidos(empleado: FlaskClient, cambios: dict[str, Any]) -> None:
    abrir(empleado)

    respuesta = gasto(empleado, **cambios)

    assert respuesta.status_code == 400


def test_anular_un_gasto(empleado: FlaskClient) -> None:
    abrir(empleado)
    id_gasto = gasto(empleado).get_json()["id"]

    respuesta = enviar(empleado, "POST", f"/api/gastos/{id_gasto}/anular")

    assert respuesta.status_code == 200
    assert respuesta.get_json()["anulado"] is True
    caja = empleado.get("/api/caja").get_json()
    assert caja["gastos_efectivo"] == 0
    assert caja["gastos"][0]["anulado"] is True  # sigue en la lista, marcado


def test_un_gasto_no_se_anula_dos_veces(empleado: FlaskClient) -> None:
    abrir(empleado)
    id_gasto = gasto(empleado).get_json()["id"]
    enviar(empleado, "POST", f"/api/gastos/{id_gasto}/anular")

    respuesta = enviar(empleado, "POST", f"/api/gastos/{id_gasto}/anular")

    assert respuesta.status_code == 409
    assert respuesta.get_json()["error"]["codigo"] == "gasto_ya_anulado"


def test_un_gasto_que_no_existe(empleado: FlaskClient) -> None:
    respuesta = enviar(empleado, "POST", "/api/gastos/99999/anular")

    assert respuesta.status_code == 404


def test_un_gasto_de_una_caja_cerrada_no_se_anula(empleado: FlaskClient) -> None:
    abrir(empleado)
    id_gasto = gasto(empleado).get_json()["id"]
    enviar(empleado, "POST", "/api/caja/cerrar")

    respuesta = enviar(empleado, "POST", f"/api/gastos/{id_gasto}/anular")

    assert respuesta.status_code == 409
    assert respuesta.get_json()["error"]["codigo"] == "caja_cerrada"


# --- Cerrar ---


def test_cerrar_la_caja(empleado: FlaskClient, muzza: int) -> None:
    abrir(empleado)
    vender_muzza(empleado, muzza)
    gasto(empleado)

    respuesta = enviar(empleado, "POST", "/api/caja/cerrar")

    assert respuesta.status_code == 200
    datos = respuesta.get_json()
    assert datos["abierta"] is False and datos["cerrada_en"] is not None
    assert (datos["efectivo_esperado"], datos["transferencia_esperada"]) == (51000, 124500)
    assert empleado.get("/api/caja").status_code == 404  # ya no hay caja abierta
    assert vender_muzza(empleado, muzza).get_json()["error"]["codigo"] == "no_hay_caja_abierta"


def test_no_se_cierra_sin_caja(empleado: FlaskClient) -> None:
    respuesta = enviar(empleado, "POST", "/api/caja/cerrar")

    assert respuesta.status_code == 409
    assert respuesta.get_json()["error"]["codigo"] == "no_hay_caja_abierta"


# --- Permisos y seguridad ---


def test_el_admin_tambien_maneja_la_caja(cliente: FlaskClient, muzza: int) -> None:
    entrar_como(cliente, "admin")

    assert abrir(cliente).status_code == 201
    assert cliente.get("/api/caja").status_code == 200


def test_sin_sesion_no_se_ve_la_caja(cliente: FlaskClient, muzza: int) -> None:
    assert cliente.get("/api/caja").status_code == 401


def test_sin_codigo_csrf_no_se_abre(empleado: FlaskClient) -> None:
    datos = {"efectivo_inicial": 0, "transferencia_inicial": 0}
    respuesta = empleado.post("/api/caja", json=datos)

    assert respuesta.status_code == 403
    assert empleado.get("/api/caja").status_code == 404
