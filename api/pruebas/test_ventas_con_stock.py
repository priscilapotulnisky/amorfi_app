"""Pruebas del stock en las ventas: descontar al vender, rechazar sin stock, devolver al anular."""

import threading
import time

import pytest
from ayudantes import CONTRASENA, entrar_como, enviar
from flask import Flask
from flask.testing import FlaskClient

from amorfi.extensiones import db
from amorfi.modelos import Categoria, MedioDePago, MovimientoDeStock, Rol, TipoDeMovimiento, Venta
from amorfi.repositorios import movimientos_de_stock
from amorfi.servicios.caja import abrir_caja
from amorfi.servicios.productos import DatosDeProducto, crear_producto
from amorfi.servicios.stock import (
    ItemDeProduccion,
    StockInsuficiente,
    cargar_produccion,
    consultar_stock,
)
from amorfi.servicios.usuarios import crear_usuario
from amorfi.servicios.ventas import (
    DatosDeVenta,
    ItemDeProducto,
    ItemLibre,
    ItemMitiMiti,
    ItemPedido,
    anular_venta,
    registrar_venta,
)


@pytest.fixture
def ids(bd: None) -> dict[str, int]:
    """Un empleado, productos con y sin stock, y producción: 10 carne, 5 humita, 2 flanes."""
    empleado = crear_usuario("empleado", "Empleado", CONTRASENA, Rol.EMPLEADO)

    def crear(nombre: str, categoria: Categoria, precio: int) -> int:
        return crear_producto(DatosDeProducto(nombre, categoria, precio, precio)).id

    ids = {
        "usuario": empleado.id,
        "carne": crear("Carne", Categoria.EMPANADA_COMUN, 2200),
        "humita": crear("Humita", Categoria.EMPANADA_COMUN, 2200),
        "flan": crear("Flan", Categoria.POSTRE, 6000),
        "fatay": crear("Fatay", Categoria.FATAY, 3500),
        "muzza": crear("Muzzarella", Categoria.PIZZA, 8000),
        "fuga": crear("Fugazzeta", Categoria.PIZZA, 8000),
        "coca": crear("Coca", Categoria.OTRO, 3000),
    }
    cargar_produccion(
        [
            ItemDeProduccion(ids["carne"], 10),
            ItemDeProduccion(ids["humita"], 5),
            ItemDeProduccion(ids["flan"], 2),
        ],
        empleado.id,
    )
    abrir_caja(0, 0, empleado.id)
    return ids


def vender(ids: dict[str, int], items: list[ItemPedido], total: int) -> Venta:
    return registrar_venta(DatosDeVenta(MedioDePago.EFECTIVO, items, total, 0), ids["usuario"])


def stock_por_nombre() -> dict[str, int]:
    return {s.producto.nombre: s.cantidad for s in consultar_stock()}


# --- Vender ---


def test_la_venta_descuenta_el_stock(ids: dict[str, int]) -> None:
    vender(ids, [ItemDeProducto(ids["carne"], 3), ItemDeProducto(ids["flan"])], 12600)

    stock_actual = stock_por_nombre()
    assert (stock_actual["Carne"], stock_actual["Humita"], stock_actual["Flan"]) == (7, 5, 1)


def test_cada_producto_es_un_movimiento_de_venta(ids: dict[str, int]) -> None:
    venta = vender(ids, [ItemDeProducto(ids["carne"], 3), ItemDeProducto(ids["flan"])], 12600)

    salidas = movimientos_de_stock.de_la_venta(venta.id, TipoDeMovimiento.VENTA)
    assert sorted((m.producto_id, m.cantidad) for m in salidas) == sorted(
        [(ids["carne"], -3), (ids["flan"], -1)]
    )
    assert all(m.usuario_id == ids["usuario"] for m in salidas)


def test_el_mismo_producto_en_varios_items_se_suma(ids: dict[str, int]) -> None:
    # 6 + 6 = 12 de carne, y hay 10: no alcanza, aunque cada ítem solo sí alcanzaría.
    with pytest.raises(StockInsuficiente):
        vender(ids, [ItemDeProducto(ids["carne"], 6), ItemDeProducto(ids["carne"], 6)], 26400)


def test_se_puede_vender_todo_lo_que_hay(ids: dict[str, int]) -> None:
    vender(ids, [ItemDeProducto(ids["humita"], 5)], 11000)

    assert stock_por_nombre()["Humita"] == 0


def test_sin_stock_no_se_vende_ni_se_guarda_nada(ids: dict[str, int]) -> None:
    with pytest.raises(StockInsuficiente) as error:
        vender(
            ids,
            [
                ItemDeProducto(ids["carne"], 2),  # alcanza
                ItemDeProducto(ids["humita"], 6),  # hay 5
                ItemDeProducto(ids["fatay"]),  # nunca se cocinó
            ],
            21100,
        )

    assert str(error.value) == (
        "No hay stock suficiente: Humita (se piden 6, hay 5); Fatay (se piden 1, hay 0)."
    )
    assert [(f.nombre, f.pedido, f.disponible) for f in error.value.faltantes] == [
        ("Humita", 6, 5),
        ("Fatay", 1, 0),
    ]
    db.session.rollback()  # como hace la app al terminar el pedido
    assert db.session.query(Venta).count() == 0
    assert stock_por_nombre()["Carne"] == 10  # la carne tampoco se descontó


def test_lo_que_no_lleva_stock_se_vende_sin_produccion(ids: dict[str, int]) -> None:
    venta = vender(
        ids,
        [
            ItemDeProducto(ids["muzza"]),
            ItemDeProducto(ids["coca"]),
            ItemMitiMiti(ids["muzza"], ids["fuga"]),
            ItemLibre("Baño", 500),
        ],
        19500,
    )

    assert movimientos_de_stock.de_la_venta(venta.id, TipoDeMovimiento.VENTA) == []


# --- Anular ---


def test_anular_devuelve_el_stock(ids: dict[str, int]) -> None:
    venta = vender(ids, [ItemDeProducto(ids["carne"], 4), ItemDeProducto(ids["muzza"])], 16800)
    assert stock_por_nombre()["Carne"] == 6

    anular_venta(venta.id, ids["usuario"])

    assert stock_por_nombre()["Carne"] == 10
    devueltos = movimientos_de_stock.de_la_venta(venta.id, TipoDeMovimiento.ANULACION)
    assert [(m.producto_id, m.cantidad) for m in devueltos] == [(ids["carne"], 4)]


def test_lo_devuelto_se_puede_volver_a_vender(ids: dict[str, int]) -> None:
    venta = vender(ids, [ItemDeProducto(ids["humita"], 5)], 11000)
    anular_venta(venta.id, ids["usuario"])

    vender(ids, [ItemDeProducto(ids["humita"], 5)], 11000)

    assert stock_por_nombre()["Humita"] == 0


# --- Dos ventas a la vez ---


def test_dos_ventas_a_la_vez_no_venden_la_ultima_empanada_dos_veces(
    app: Flask, ids: dict[str, int], monkeypatch: pytest.MonkeyPatch
) -> None:
    # Hay 2 flanes: se vende 1 para que quede exactamente 1.
    vender(ids, [ItemDeProducto(ids["flan"])], 6000)

    # El control de stock se demora a propósito: así las dos ventas seguro se cruzan.
    # Sin el bloqueo, las dos leerían "hay 1" y las dos venderían.
    consultar_original = movimientos_de_stock.stock_por_producto

    def consultar_lento(productos: set[int] | None = None) -> dict[int, int]:
        resultado = consultar_original(productos)
        time.sleep(0.3)
        return resultado

    monkeypatch.setattr(movimientos_de_stock, "stock_por_producto", consultar_lento)

    resultados: list[str] = []
    largada = threading.Barrier(2)

    def vender_en_otro_hilo() -> None:
        # Cada hilo tiene su propia conexión a la base, como dos pedidos de verdad.
        with app.app_context():
            largada.wait()
            try:
                vender(ids, [ItemDeProducto(ids["flan"])], 6000)
                resultados.append("vendida")
            except StockInsuficiente:
                resultados.append("sin stock")

    hilos = [threading.Thread(target=vender_en_otro_hilo) for _ in range(2)]
    for hilo in hilos:
        hilo.start()
    for hilo in hilos:
        hilo.join(timeout=10)

    assert sorted(resultados) == ["sin stock", "vendida"]
    db.session.rollback()  # para leer lo que guardaron los otros hilos
    monkeypatch.undo()
    assert stock_por_nombre()["Flan"] == 0
    movimientos = db.session.query(MovimientoDeStock).filter_by(producto_id=ids["flan"]).all()
    assert sum(m.cantidad for m in movimientos) == 0


# --- La ruta ---


def test_la_ruta_dice_que_falta(cliente: FlaskClient, ids: dict[str, int]) -> None:
    entrar_como(cliente, "empleado")

    respuesta = enviar(
        cliente,
        "POST",
        "/api/ventas",
        {
            "medio_de_precios": "efectivo",
            "items": [{"tipo": "producto", "producto_id": ids["flan"], "cantidad": 3}],
            "pagado_efectivo": 18000,
            "pagado_transferencia": 0,
        },
    )

    assert respuesta.status_code == 400
    assert respuesta.get_json()["error"] == {
        "codigo": "stock_insuficiente",
        "mensaje": "No hay stock suficiente: Flan (se piden 3, hay 2).",
        "faltantes": [{"producto_id": ids["flan"], "nombre": "Flan", "pedido": 3, "disponible": 2}],
    }
