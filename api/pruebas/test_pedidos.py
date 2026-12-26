"""Pruebas de los pedidos por cobrar: guardarlos, editarlos, cancelarlos y cobrarlos, con
su stock (que se reserva al guardar y nunca se cuenta dos veces)."""

import pytest
from ayudantes import CONTRASENA, entrar_como, enviar
from flask.testing import FlaskClient

from amorfi.extensiones import db
from amorfi.modelos import (
    Categoria,
    FormaDePizza,
    MedioDePrecios,
    MovimientoDeStock,
    Rol,
    TipoDeMovimiento,
)
from amorfi.servicios.caja import abrir_caja
from amorfi.servicios.pedidos import (
    DatosDeCobro,
    DatosDePedido,
    PedidoCerrado,
    PedidoNoEncontrado,
    cancelar_pedido,
    cobrar_pedido,
    editar_pedido,
    guardar_pedido,
    listar_pendientes,
)
from amorfi.servicios.precios import PagoInvalido
from amorfi.servicios.productos import DatosDeProducto, crear_producto
from amorfi.servicios.stock import ItemDeProduccion, cargar_produccion, consultar_stock
from amorfi.servicios.usuarios import crear_usuario
from amorfi.servicios.ventas import (
    ItemDeProducto,
    ItemInvalido,
    ItemLibre,
    SinCajaAbierta,
    anular_venta,
)

PIEDRA = FormaDePizza.PIEDRA
EFECTIVO = MedioDePrecios.EFECTIVO


@pytest.fixture
def ids(bd: None) -> dict[str, int]:
    """Un empleado, una pizza, carne (10 en stock) y flan (sin stock). Sin caja abierta."""
    empleado = crear_usuario("empleado", "Empleado", CONTRASENA, Rol.EMPLEADO)

    def crear(nombre: str, categoria: Categoria, efectivo: int, transferencia: int) -> int:
        return crear_producto(DatosDeProducto(nombre, categoria, efectivo, transferencia)).id

    ids = {
        "usuario": empleado.id,
        "muzza": crear("Muzzarella", Categoria.PIZZA, 8000, 8500),
        "carne": crear("Carne", Categoria.EMPANADA_COMUN, 2200, 2200),
        "flan": crear("Flan", Categoria.POSTRE, 6000, 6500),
    }
    cargar_produccion([ItemDeProduccion(ids["carne"], 10)], empleado.id)
    return ids


def stock_de(nombre: str) -> int:
    return {s.producto.nombre: s.cantidad for s in consultar_stock()}[nombre]


def producido(producto_id: int) -> list[int]:
    """Las cantidades de cada movimiento de producción del producto, en orden."""
    movimientos = (
        db.session.query(MovimientoDeStock)
        .filter_by(producto_id=producto_id, tipo=TipoDeMovimiento.PRODUCCION)
        .order_by(MovimientoDeStock.id)
    )
    return [movimiento.cantidad for movimiento in movimientos]


def un_pedido(ids: dict[str, int], carne: int = 4, cliente: str | None = " Juan ") -> int:
    """Guarda un pedido de una muzzarella, carne y un baño; devuelve su id."""
    items: list[ItemDeProducto | ItemLibre] = [
        ItemDeProducto(ids["muzza"], forma=PIEDRA),
        ItemDeProducto(ids["carne"], carne),
        ItemLibre("Baño", 500),
    ]
    return guardar_pedido(DatosDePedido(items, cliente, "sin aceitunas"), ids["usuario"]).id


def en_efectivo(total: int) -> DatosDeCobro:
    return DatosDeCobro(EFECTIVO, total, 0)


# Lo que sale un_pedido() en efectivo: 8000 + 4 x 2200 + 500.
TOTAL = 8000 + 4 * 2200 + 500


# --- Guardar ---


def test_guardar_reserva_el_stock_y_no_necesita_caja(ids: dict[str, int]) -> None:
    id_pedido = un_pedido(ids)

    (pendiente,) = listar_pendientes()
    assert pendiente.id == id_pedido
    assert (pendiente.cliente, pendiente.nota) == ("Juan", "sin aceitunas")
    assert [item.cantidad for item in pendiente.items] == [1, 4, 1]
    assert stock_de("Carne") == 10 - 4


def test_si_no_alcanza_el_stock_lo_que_falta_se_arma_en_el_momento(ids: dict[str, int]) -> None:
    un_pedido(ids, carne=12)

    assert stock_de("Carne") == 0
    assert producido(ids["carne"]) == [10, 2]


def test_un_item_que_no_esta_bien_no_guarda_nada(ids: dict[str, int]) -> None:
    sin_forma = DatosDePedido([ItemDeProducto(ids["muzza"])])

    with pytest.raises(ItemInvalido):
        guardar_pedido(sin_forma, ids["usuario"])

    assert listar_pendientes() == []


# --- Editar y cancelar ---


def test_editar_libera_lo_de_antes_y_reserva_lo_nuevo(ids: dict[str, int]) -> None:
    id_pedido = un_pedido(ids)

    nuevos = [ItemDeProducto(ids["carne"], 2), ItemDeProducto(ids["flan"])]
    pedido = editar_pedido(id_pedido, DatosDePedido(nuevos, "Juan", None), ids["usuario"])

    assert [(item.producto_id, item.cantidad) for item in pedido.items] == [
        (ids["carne"], 2),
        (ids["flan"], 1),
    ]
    assert pedido.nota is None
    assert stock_de("Carne") == 10 - 2
    assert stock_de("Flan") == 0  # no había: se armó en el momento
    assert producido(ids["flan"]) == [1]


def test_cancelar_devuelve_el_stock_y_ya_no_se_puede_tocar(ids: dict[str, int]) -> None:
    id_pedido = un_pedido(ids)

    pedido = cancelar_pedido(id_pedido, ids["usuario"])

    assert pedido.cancelado_por_id == ids["usuario"]
    assert listar_pendientes() == []
    assert stock_de("Carne") == 10
    with pytest.raises(PedidoCerrado, match="canceló"):
        cancelar_pedido(id_pedido, ids["usuario"])
    with pytest.raises(PedidoCerrado):
        editar_pedido(id_pedido, DatosDePedido([ItemLibre("Baño", 500)]), ids["usuario"])


def test_un_pedido_que_no_existe(ids: dict[str, int]) -> None:
    with pytest.raises(PedidoNoEncontrado):
        cancelar_pedido(999_999, ids["usuario"])


# --- Cobrar ---


def test_cobrar_lo_convierte_en_una_venta_sin_contar_dos_veces_el_stock(
    ids: dict[str, int],
) -> None:
    abrir_caja(0, 0, ids["usuario"])
    id_pedido = un_pedido(ids)

    pedido, venta = cobrar_pedido(id_pedido, en_efectivo(TOTAL), ids["usuario"])

    assert (pedido.venta_id, pedido.pendiente) == (venta.id, False)
    assert (venta.total, venta.cliente, venta.nota) == (TOTAL, "Juan", "sin aceitunas")
    assert [item.forma for item in venta.items] == [PIEDRA, None, None]
    assert listar_pendientes() == []
    assert stock_de("Carne") == 10 - 4  # reservado y liberado; lo descuenta la venta

    # Anular la venta devuelve el stock como siempre.
    anular_venta(venta.id, ids["usuario"])
    assert stock_de("Carne") == 10


def test_cobrar_lo_que_se_armo_en_el_momento_no_lo_vuelve_a_producir(
    ids: dict[str, int],
) -> None:
    abrir_caja(0, 0, ids["usuario"])
    id_pedido = un_pedido(ids, carne=12)

    cobrar_pedido(id_pedido, en_efectivo(8000 + 12 * 2200 + 500), ids["usuario"])

    assert stock_de("Carne") == 0
    assert producido(ids["carne"]) == [10, 2]


def test_cobrar_con_credito_usa_esos_precios(ids: dict[str, int]) -> None:
    abrir_caja(0, 0, ids["usuario"])
    id_pedido = un_pedido(ids)
    # Transferencia + 10%: 8500 -> 9350; 2200 -> 2420; el baño, 500 -> 550.
    total = 9350 + 4 * 2420 + 550

    _, venta = cobrar_pedido(
        id_pedido, DatosDeCobro(MedioDePrecios.CREDITO, 0, 0, pagado_credito=total), ids["usuario"]
    )

    assert (venta.total, venta.pagado_credito) == (total, total)


def test_sin_caja_abierta_no_se_cobra_y_no_cambia_nada(ids: dict[str, int]) -> None:
    id_pedido = un_pedido(ids)

    with pytest.raises(SinCajaAbierta):
        cobrar_pedido(id_pedido, en_efectivo(TOTAL), ids["usuario"])

    assert [p.id for p in listar_pendientes()] == [id_pedido]
    assert stock_de("Carne") == 10 - 4  # sigue reservado


def test_si_los_pagos_no_cierran_no_cambia_nada(ids: dict[str, int]) -> None:
    abrir_caja(0, 0, ids["usuario"])
    id_pedido = un_pedido(ids)

    with pytest.raises(PagoInvalido):
        cobrar_pedido(id_pedido, en_efectivo(TOTAL - 1), ids["usuario"])

    assert [p.id for p in listar_pendientes()] == [id_pedido]
    assert stock_de("Carne") == 10 - 4
    tipos = {m.tipo for m in db.session.query(MovimientoDeStock)}
    assert TipoDeMovimiento.LIBERACION not in tipos


def test_no_se_cobra_dos_veces(ids: dict[str, int]) -> None:
    abrir_caja(0, 0, ids["usuario"])
    id_pedido = un_pedido(ids)
    cobrar_pedido(id_pedido, en_efectivo(TOTAL), ids["usuario"])

    with pytest.raises(PedidoCerrado, match="cobró"):
        cobrar_pedido(id_pedido, en_efectivo(TOTAL), ids["usuario"])


# --- Las rutas ---


def test_las_rutas_de_punta_a_punta(cliente: FlaskClient, ids: dict[str, int]) -> None:
    entrar_como(cliente, "empleado")
    carne = {"tipo": "producto", "producto_id": ids["carne"], "cantidad": 4}

    guardado = enviar(cliente, "POST", "/api/pedidos", {"items": [carne], "cliente": "Ana"})
    assert guardado.status_code == 201
    id_pedido = guardado.get_json()["id"]
    assert guardado.get_json()["pendiente"] is True

    pendientes = cliente.get("/api/pedidos").get_json()
    assert [p["id"] for p in pendientes] == [id_pedido]

    editado = enviar(
        cliente, "PUT", f"/api/pedidos/{id_pedido}", {"items": [{**carne, "cantidad": 6}]}
    )
    assert editado.status_code == 200
    assert editado.get_json()["items"][0]["cantidad"] == 6
    assert editado.get_json()["cliente"] is None

    cobro = {"medio_de_precios": "efectivo", "pagado_efectivo": 6 * 2200, "pagado_transferencia": 0}
    sin_caja = enviar(cliente, "POST", f"/api/pedidos/{id_pedido}/cobrar", cobro)
    assert sin_caja.status_code == 400
    assert sin_caja.get_json()["error"]["codigo"] == "no_hay_caja_abierta"

    abrir_caja(0, 0, ids["usuario"])
    cobrado = enviar(cliente, "POST", f"/api/pedidos/{id_pedido}/cobrar", cobro)
    assert cobrado.status_code == 201
    datos = cobrado.get_json()
    assert datos["pedido"]["venta_id"] == datos["venta"]["id"]
    assert datos["venta"]["total"] == 6 * 2200

    otra_vez = enviar(cliente, "POST", f"/api/pedidos/{id_pedido}/cobrar", cobro)
    assert otra_vez.status_code == 409
    assert otra_vez.get_json()["error"]["codigo"] == "pedido_cerrado"
    assert cliente.get("/api/pedidos").get_json() == []


def test_cancelar_por_la_ruta(cliente: FlaskClient, ids: dict[str, int]) -> None:
    entrar_como(cliente, "empleado")
    id_pedido = un_pedido(ids)

    respuesta = enviar(cliente, "POST", f"/api/pedidos/{id_pedido}/cancelar")

    assert respuesta.status_code == 200
    assert respuesta.get_json()["cancelado_en"] is not None
    assert enviar(cliente, "POST", "/api/pedidos/999999/cancelar").status_code == 404


@pytest.mark.parametrize(
    ("datos", "codigo"),
    [
        ({"items": []}, "pedido_invalido"),
        ({"items": [{"tipo": "producto", "producto_id": 999_999}]}, "producto_no_disponible"),
    ],
    ids=["sin_items", "producto_inexistente"],
)
def test_un_pedido_que_no_esta_bien_da_400(
    cliente: FlaskClient, ids: dict[str, int], datos: dict[str, object], codigo: str
) -> None:
    entrar_como(cliente, "empleado")

    respuesta = enviar(cliente, "POST", "/api/pedidos", datos)

    assert respuesta.status_code == 400
    assert respuesta.get_json()["error"]["codigo"] == codigo


def test_sin_sesion_no_se_entra(cliente: FlaskClient, ids: dict[str, int]) -> None:
    assert cliente.get("/api/pedidos").status_code == 401
