"""Pruebas de la caja en las ventas: sin caja no se vende, y una caja cerrada no cambia."""

import pytest
from ayudantes import CONTRASENA, entrar_como, enviar
from flask.testing import FlaskClient

from amorfi.extensiones import db
from amorfi.modelos import Categoria, FormaDePizza, MedioDePrecios, Rol, Venta
from amorfi.servicios.caja import abrir_caja, cerrar_caja, consultar_caja
from amorfi.servicios.productos import DatosDeProducto, crear_producto
from amorfi.servicios.stock import ItemDeProduccion, cargar_produccion, consultar_stock
from amorfi.servicios.usuarios import crear_usuario
from amorfi.servicios.ventas import (
    DatosDeVenta,
    ItemDeProducto,
    SinCajaAbierta,
    VentaDeCajaCerrada,
    anular_venta,
    registrar_venta,
)


@pytest.fixture
def ids(bd: None) -> dict[str, int]:
    """Un empleado, una pizza y 10 empanadas de carne. Sin caja abierta."""
    empleado = crear_usuario("empleado", "Empleado", CONTRASENA, Rol.EMPLEADO)
    muzza = crear_producto(DatosDeProducto("Muzzarella", Categoria.PIZZA, 8000, 8500))
    carne = crear_producto(DatosDeProducto("Carne", Categoria.EMPANADA_COMUN, 2200, 2200))
    cargar_produccion([ItemDeProduccion(carne.id, 10)], empleado.id)
    return {"usuario": empleado.id, "muzza": muzza.id, "carne": carne.id}


def vender(ids: dict[str, int], efectivo: int = 8000, transferencia: int = 0) -> Venta:
    """Una muzzarella con precios de efectivo, pagada como se indique."""
    datos = DatosDeVenta(
        MedioDePrecios.EFECTIVO,
        [ItemDeProducto(ids["muzza"], forma=FormaDePizza.PIEDRA)],
        efectivo,
        transferencia,
    )
    return registrar_venta(datos, ids["usuario"])


def stock_de_carne() -> int:
    return next(s.cantidad for s in consultar_stock() if s.producto.nombre == "Carne")


# --- Vender ---


def test_sin_caja_abierta_no_se_vende(ids: dict[str, int]) -> None:
    with pytest.raises(SinCajaAbierta):
        vender(ids)

    assert db.session.query(Venta).count() == 0


def test_con_la_caja_cerrada_tampoco(ids: dict[str, int]) -> None:
    abrir_caja(0, 0, ids["usuario"])
    cerrar_caja(ids["usuario"])

    with pytest.raises(SinCajaAbierta):
        vender(ids)


def test_la_venta_queda_en_la_caja_abierta(ids: dict[str, int]) -> None:
    caja = abrir_caja(10000, 0, ids["usuario"])

    venta = vender(ids, efectivo=3000, transferencia=5000)

    assert venta.caja_id == caja.id
    resumen = consultar_caja(caja.id)
    assert resumen.cantidad_de_ventas == 1
    assert (resumen.efectivo_esperado, resumen.transferencia_esperada) == (13000, 5000)


def test_cada_jornada_tiene_sus_ventas(ids: dict[str, int]) -> None:
    primera = abrir_caja(0, 0, ids["usuario"])
    vender(ids)
    cerrar_caja(ids["usuario"])
    segunda = abrir_caja(0, 0, ids["usuario"])
    vender(ids)
    vender(ids)

    assert consultar_caja(primera.id).cantidad_de_ventas == 1
    assert consultar_caja(segunda.id).cantidad_de_ventas == 2


# --- Anular ---


def test_anular_en_la_caja_abierta_descuenta_de_la_caja(ids: dict[str, int]) -> None:
    caja = abrir_caja(10000, 0, ids["usuario"])
    venta = vender(ids)

    anular_venta(venta.id, ids["usuario"])

    assert consultar_caja(caja.id).efectivo_esperado == 10000


def test_una_venta_de_una_caja_cerrada_no_se_anula(ids: dict[str, int]) -> None:
    caja = abrir_caja(0, 0, ids["usuario"])
    datos = DatosDeVenta(MedioDePrecios.EFECTIVO, [ItemDeProducto(ids["carne"], 4)], 8800, 0)
    venta = registrar_venta(datos, ids["usuario"])
    cerrar_caja(ids["usuario"])
    abrir_caja(0, 0, ids["usuario"])  # aunque haya otra abierta

    with pytest.raises(VentaDeCajaCerrada):
        anular_venta(venta.id, ids["usuario"])

    db.session.rollback()
    assert not venta.anulada
    assert stock_de_carne() == 6  # el stock tampoco volvió
    assert caja.efectivo_esperado == 8800  # el cierre no cambió


# --- Las rutas ---


def test_la_ruta_avisa_que_no_hay_caja(cliente: FlaskClient, ids: dict[str, int]) -> None:
    entrar_como(cliente, "empleado")

    respuesta = enviar(
        cliente,
        "POST",
        "/api/ventas",
        {
            "medio_de_precios": "efectivo",
            "items": [{"tipo": "producto", "producto_id": ids["muzza"], "forma": "piedra"}],
            "pagado_efectivo": 8000,
            "pagado_transferencia": 0,
        },
    )

    assert respuesta.status_code == 400
    assert respuesta.get_json()["error"]["codigo"] == "no_hay_caja_abierta"


def test_la_ruta_no_anula_ventas_de_cajas_cerradas(
    cliente: FlaskClient, ids: dict[str, int]
) -> None:
    abrir_caja(0, 0, ids["usuario"])
    venta = vender(ids)
    cerrar_caja(ids["usuario"])
    entrar_como(cliente, "empleado")

    respuesta = enviar(cliente, "POST", f"/api/ventas/{venta.id}/anular")

    assert respuesta.status_code == 409
    assert respuesta.get_json()["error"]["codigo"] == "caja_cerrada"
