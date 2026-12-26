"""Pruebas de las rutas de ventas: registrar, consultar y anular."""

from typing import Any

import pytest
from ayudantes import CONTRASENA, entrar_como, enviar
from flask.testing import FlaskClient
from werkzeug.test import TestResponse

from amorfi.modelos import Categoria, Rol
from amorfi.servicios.caja import abrir_caja
from amorfi.servicios.productos import DatosDeProducto, crear_producto, modificar_producto
from amorfi.servicios.usuarios import crear_usuario


@pytest.fixture
def ids(bd: None) -> dict[str, int]:
    """Usuarios y productos; devuelve los ids de los productos."""
    crear_usuario("admin", "Admin", CONTRASENA, Rol.ADMINISTRADOR)
    empleado = crear_usuario("empleado", "Empleado", CONTRASENA, Rol.EMPLEADO)
    abrir_caja(0, 0, empleado.id)
    muzza = crear_producto(DatosDeProducto("Muzzarella", Categoria.PIZZA, 8000, 8500))
    fugazzeta = crear_producto(DatosDeProducto("Fugazzeta", Categoria.PIZZA, 8500, 9000))
    vieja = crear_producto(DatosDeProducto("Vieja", Categoria.PIZZA, 1000, 1000))
    modificar_producto(vieja.id, activo=False)
    return {"muzza": muzza.id, "fugazzeta": fugazzeta.id, "vieja": vieja.id}


@pytest.fixture
def empleado(cliente: FlaskClient, ids: dict[str, int]) -> FlaskClient:
    """Un cliente con la sesión del empleado iniciada."""
    entrar_como(cliente, "empleado")
    return cliente


def una_venta(ids: dict[str, int], **cambios: Any) -> dict[str, Any]:
    """Una venta válida: una muzzarella en efectivo. Se le pueden cambiar campos."""
    return {
        "medio_de_precios": "efectivo",
        "items": [{"tipo": "producto", "producto_id": ids["muzza"], "forma": "piedra"}],
        "pagado_efectivo": 8000,
        "pagado_transferencia": 0,
        **cambios,
    }


def registrar(cliente: FlaskClient, venta: Any) -> TestResponse:
    return enviar(cliente, "POST", "/api/ventas", venta)


# --- Registrar ---


def test_el_empleado_registra_una_venta(empleado: FlaskClient, ids: dict[str, int]) -> None:
    venta = una_venta(
        ids,
        medio_de_precios="transferencia",
        items=[
            {"tipo": "producto", "producto_id": ids["muzza"], "cantidad": 2, "forma": "molde"},
            {
                "tipo": "miti_miti",
                "producto_id": ids["muzza"],
                "segundo_producto_id": ids["fugazzeta"],
                "forma": "piedra",
            },
            {"tipo": "libre", "nombre": "Baño", "precio": 500},
        ],
        descuento=500,
        pagado_efectivo=10000,
        pagado_transferencia=16000,
        cliente="Juan",
        nota="sin aceitunas",
    )

    respuesta = registrar(empleado, venta)

    assert respuesta.status_code == 201
    datos = respuesta.get_json()
    # 2 x 8500 + miti (4250 + 4500 = 8750 -> 9000) + 500 = 26500; menos 500 = 26000
    assert (datos["subtotal"], datos["descuento"], datos["total"]) == (26500, 500, 26000)
    assert [item["nombre"] for item in datos["items"]] == [
        "Muzzarella",
        "Miti miti: Muzzarella / Fugazzeta",
        "Baño",
    ]
    assert [item["forma"] for item in datos["items"]] == ["molde", "piedra", None]
    assert (datos["cliente"], datos["nota"], datos["anulada"]) == ("Juan", "sin aceitunas", False)


@pytest.mark.parametrize(
    ("cambios", "codigo"),
    [
        ({"pagado_efectivo": 5000}, "pago_invalido"),
        ({"descuento": 9000, "pagado_efectivo": 0}, "descuento_invalido"),
        ({"items": [{"tipo": "producto", "producto_id": 999_999}]}, "producto_no_disponible"),
    ],
    ids=["pago", "descuento", "producto_inexistente"],
)
def test_una_venta_que_no_cierra_da_400_con_su_codigo(
    empleado: FlaskClient, ids: dict[str, int], cambios: dict[str, Any], codigo: str
) -> None:
    respuesta = registrar(empleado, una_venta(ids, **cambios))

    assert respuesta.status_code == 400
    assert respuesta.get_json()["error"]["codigo"] == codigo


def test_no_se_puede_vender_un_producto_desactivado(
    empleado: FlaskClient, ids: dict[str, int]
) -> None:
    venta = una_venta(
        ids, items=[{"tipo": "producto", "producto_id": ids["vieja"]}], pagado_efectivo=1000
    )

    respuesta = registrar(empleado, venta)

    assert respuesta.get_json()["error"]["codigo"] == "producto_no_disponible"


@pytest.mark.parametrize(
    ("cambios", "campo"),
    [
        ({"items": []}, "items"),
        ({"items": [{"tipo": "combo"}]}, "items.0"),
        ({"items": [{"tipo": "libre", "nombre": "Baño"}]}, "items.0.libre.precio"),
        ({"items": [{"tipo": "producto", "producto_id": "1"}]}, "items.0.producto.producto_id"),
        (
            {"items": [{"tipo": "producto", "producto_id": 1, "forma": "horno"}]},
            "items.0.producto.forma",
        ),
        ({"pagado_efectivo": -1}, "pagado_efectivo"),
        ({"medio_de_precios": "tarjeta"}, "medio_de_precios"),
        ({"total": 8000}, "total"),
    ],
    ids=[
        "sin_items",
        "tipo_raro",
        "libre_sin_precio",
        "id_texto",
        "forma_rara",
        "pago_negativo",
        "medio",
        "de_mas",
    ],
)
def test_rechaza_datos_mal_formados(
    empleado: FlaskClient, ids: dict[str, int], cambios: dict[str, Any], campo: str
) -> None:
    respuesta = registrar(empleado, una_venta(ids, **cambios))

    assert respuesta.status_code == 400
    assert respuesta.get_json()["error"]["campos"] == [campo]


def test_registrar_sin_codigo_csrf_se_rechaza(empleado: FlaskClient, ids: dict[str, int]) -> None:
    assert empleado.post("/api/ventas", json=una_venta(ids)).status_code == 403


def test_sin_sesion_no_se_puede_vender(cliente: FlaskClient, ids: dict[str, int]) -> None:
    assert registrar(cliente, una_venta(ids)).status_code == 401


# --- Consultar ---


def test_consultar_una_venta(empleado: FlaskClient, ids: dict[str, int]) -> None:
    id_venta = registrar(empleado, una_venta(ids)).get_json()["id"]

    respuesta = empleado.get(f"/api/ventas/{id_venta}")

    assert respuesta.status_code == 200
    assert respuesta.get_json()["total"] == 8000


def test_consultar_una_venta_que_no_existe_da_404(empleado: FlaskClient) -> None:
    respuesta = empleado.get("/api/ventas/999999")

    assert respuesta.status_code == 404
    assert respuesta.get_json()["error"]["codigo"] == "venta_no_encontrada"


# --- Anular ---


def anular(cliente: FlaskClient, id_venta: int) -> TestResponse:
    return enviar(cliente, "POST", f"/api/ventas/{id_venta}/anular")


def test_el_empleado_anula_una_venta(empleado: FlaskClient, ids: dict[str, int]) -> None:
    id_venta = registrar(empleado, una_venta(ids)).get_json()["id"]

    respuesta = anular(empleado, id_venta)

    assert respuesta.status_code == 200
    datos = respuesta.get_json()
    assert datos["anulada"] is True
    assert datos["anulada_en"] is not None
    assert datos["anulada_por_id"] == datos["usuario_id"]
    # No se borró: se puede seguir consultando.
    assert empleado.get(f"/api/ventas/{id_venta}").get_json()["anulada"] is True


def test_anular_dos_veces_da_409(empleado: FlaskClient, ids: dict[str, int]) -> None:
    id_venta = registrar(empleado, una_venta(ids)).get_json()["id"]
    anular(empleado, id_venta)

    respuesta = anular(empleado, id_venta)

    assert respuesta.status_code == 409
    assert respuesta.get_json()["error"]["codigo"] == "venta_ya_anulada"


def test_anular_una_venta_que_no_existe_da_404(empleado: FlaskClient) -> None:
    assert anular(empleado, 999_999).status_code == 404


def test_anular_sin_codigo_csrf_se_rechaza(empleado: FlaskClient, ids: dict[str, int]) -> None:
    id_venta = registrar(empleado, una_venta(ids)).get_json()["id"]

    assert empleado.post(f"/api/ventas/{id_venta}/anular").status_code == 403
