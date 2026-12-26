"""Pruebas del servicio que registra ventas, contra la base de pruebas."""

from collections.abc import Callable

import pytest

from amorfi.extensiones import db
from amorfi.modelos import Categoria, FormaDePizza, MedioDePrecios, Rol, TipoDeItem, Venta
from amorfi.servicios.caja import abrir_caja
from amorfi.servicios.precios import DescuentoInvalido, PagoInvalido
from amorfi.servicios.productos import (
    DatosDeProducto,
    crear_producto,
    modificar_producto,
)
from amorfi.servicios.stock import ItemDeProduccion, cargar_produccion
from amorfi.servicios.usuarios import crear_usuario
from amorfi.servicios.ventas import (
    DatosDeVenta,
    ItemDeProducto,
    ItemInvalido,
    ItemLibre,
    ItemMitiMiti,
    ItemPedido,
    MitiMitiInvalido,
    ProductoNoDisponible,
    VentaSinItems,
    registrar_venta,
)

pytestmark = pytest.mark.usefixtures("bd")

EFECTIVO = MedioDePrecios.EFECTIVO
TRANSFERENCIA = MedioDePrecios.TRANSFERENCIA
CREDITO = MedioDePrecios.CREDITO


@pytest.fixture
def ids() -> dict[str, int]:
    """Un empleado y algunos productos (uno desactivado, y empanadas con stock)."""
    usuario = crear_usuario("ana", "Ana", "una contraseña de prueba", Rol.EMPLEADO)
    productos = {
        "muzza": DatosDeProducto("Muzzarella", Categoria.PIZZA, 8000, 8500),
        "fugazzeta": DatosDeProducto("Fugazzeta", Categoria.PIZZA, 8500, 9000),
        "carne": DatosDeProducto("Carne", Categoria.EMPANADA_COMUN, 2200, 2200),
        "vieja": DatosDeProducto("Vieja", Categoria.PIZZA, 1000, 1000),
    }
    ids = {clave: crear_producto(datos).id for clave, datos in productos.items()}
    modificar_producto(ids["vieja"], activo=False)
    cargar_produccion([ItemDeProduccion(ids["carne"], 100)], usuario.id)
    abrir_caja(0, 0, usuario.id)
    return {"usuario": usuario.id, **ids}


def vender(
    ids: dict[str, int],
    items: list[ItemPedido],
    efectivo: int,
    transferencia: int = 0,
    medio: MedioDePrecios = EFECTIVO,
    descuento: int = 0,
    credito: int = 0,
) -> Venta:
    datos = DatosDeVenta(medio, items, efectivo, transferencia, descuento, pagado_credito=credito)
    return registrar_venta(datos, ids["usuario"])


def cantidad_de_ventas() -> int:
    return db.session.query(Venta).count()


# --- Ventas que se registran ---


def test_vender_un_producto_al_precio_de_efectivo(ids: dict[str, int]) -> None:
    venta = vender(
        ids, [ItemDeProducto(ids["muzza"], cantidad=2, forma=FormaDePizza.PIEDRA)], efectivo=16000
    )

    assert venta.id is not None
    assert venta.usuario_id == ids["usuario"]
    assert (venta.subtotal, venta.total) == (16000, 16000)
    (item,) = venta.items
    assert (item.tipo, item.nombre, item.cantidad) == (TipoDeItem.PRODUCTO, "Muzzarella", 2)
    assert (item.precio_unitario, item.subtotal) == (8000, 16000)


def test_con_precios_de_transferencia_se_cobra_ese_precio(ids: dict[str, int]) -> None:
    venta = vender(
        ids,
        [ItemDeProducto(ids["muzza"], forma=FormaDePizza.PIEDRA)],
        0,
        transferencia=8500,
        medio=TRANSFERENCIA,
    )

    assert venta.total == 8500


def test_con_credito_todo_sale_el_precio_de_transferencia_mas_10(ids: dict[str, int]) -> None:
    venta = vender(
        ids,
        [
            ItemDeProducto(ids["muzza"], forma=FormaDePizza.PIEDRA),  # 8500 + 10% = 9350
            # Como por transferencia: 4250 + 4500 = 8750 -> 9000; + 10% = 9900
            ItemMitiMiti(ids["muzza"], ids["fugazzeta"], forma=FormaDePizza.PIEDRA),
            ItemLibre("Baño", 500),  # 500 + 10% = 550
        ],
        0,
        credito=9350 + 9900 + 550,
        medio=CREDITO,
    )

    assert venta.medio_de_precios is CREDITO
    assert venta.pagado_credito == 19800
    assert [item.precio_unitario for item in venta.items] == [9350, 9900, 550]
    assert venta.total == 19800


def test_miti_miti(ids: dict[str, int]) -> None:
    venta = vender(
        ids,
        [ItemMitiMiti(ids["muzza"], ids["fugazzeta"], forma=FormaDePizza.PIEDRA)],
        efectivo=8500,
    )

    (item,) = venta.items
    assert item.tipo is TipoDeItem.MITI_MITI
    assert item.nombre == "Miti miti: Muzzarella / Fugazzeta"
    # (4000 + 4250) = 8250 -> redondeado hacia arriba a $8500
    assert item.precio_unitario == 8500


def test_item_libre(ids: dict[str, int]) -> None:
    venta = vender(ids, [ItemLibre("  Baño ", 500)], efectivo=500)

    (item,) = venta.items
    assert (item.tipo, item.nombre, item.precio_unitario) == (TipoDeItem.LIBRE, "Baño", 500)
    assert item.producto_id is None


def test_venta_completa_con_descuento_y_pago_dividido(ids: dict[str, int]) -> None:
    items: list[ItemPedido] = [
        ItemDeProducto(ids["muzza"], forma=FormaDePizza.PIEDRA),  # 8500 (transferencia)
        ItemDeProducto(ids["carne"], cantidad=6),  # 6 x 2200 = 13200
        ItemMitiMiti(
            ids["muzza"], ids["fugazzeta"], forma=FormaDePizza.PIEDRA
        ),  # (4250 + 4500) = 8750 -> 9000
        ItemLibre("Baño", 500),
    ]

    venta = vender(
        ids, items, efectivo=20000, transferencia=11000, medio=TRANSFERENCIA, descuento=200
    )

    assert venta.subtotal == 31200
    assert venta.descuento == 200
    assert venta.total == 31000
    assert (venta.pagado_efectivo, venta.pagado_transferencia) == (20000, 11000)
    assert [item.subtotal for item in venta.items] == [8500, 13200, 9000, 500]


def test_cliente_y_nota_son_opcionales_y_se_limpian(ids: dict[str, int]) -> None:
    datos = DatosDeVenta(
        EFECTIVO,
        [ItemDeProducto(ids["muzza"], forma=FormaDePizza.PIEDRA)],
        8000,
        0,
        cliente="  Juan ",
        nota="   ",
    )

    venta = registrar_venta(datos, ids["usuario"])

    assert venta.cliente == "Juan"
    assert venta.nota is None


def test_un_cambio_de_precio_no_cambia_las_ventas_hechas(ids: dict[str, int]) -> None:
    venta = vender(ids, [ItemDeProducto(ids["muzza"], forma=FormaDePizza.PIEDRA)], efectivo=8000)

    modificar_producto(ids["muzza"], nombre="Muzza", precio_efectivo=9000)

    assert venta.items[0].precio_unitario == 8000
    assert venta.items[0].nombre == "Muzzarella"
    assert venta.total == 8000


def test_cada_pizza_guarda_su_forma(ids: dict[str, int]) -> None:
    venta = vender(
        ids,
        [
            ItemDeProducto(ids["muzza"], forma=FormaDePizza.MOLDE),
            ItemMitiMiti(ids["muzza"], ids["fugazzeta"], forma=FormaDePizza.PIEDRA),
            ItemDeProducto(ids["carne"]),
        ],
        efectivo=8000 + 8500 + 2200,
    )

    assert [item.forma for item in venta.items] == [FormaDePizza.MOLDE, FormaDePizza.PIEDRA, None]


# --- Ventas que se rechazan (y no se guarda nada) ---


@pytest.mark.parametrize(
    ("item", "mensaje"),
    [
        (lambda ids: ItemDeProducto(ids["muzza"]), "Falta elegir"),
        (lambda ids: ItemMitiMiti(ids["muzza"], ids["fugazzeta"]), "Falta elegir"),
        (lambda ids: ItemDeProducto(ids["carne"], forma=FormaDePizza.PIEDRA), "Solo las pizzas"),
    ],
    ids=["pizza_sin_forma", "miti_miti_sin_forma", "empanada_con_forma"],
)
def test_la_forma_es_obligatoria_en_las_pizzas_y_solo_en_ellas(
    ids: dict[str, int], item: Callable[[dict[str, int]], ItemPedido], mensaje: str
) -> None:
    with pytest.raises(ItemInvalido, match=mensaje):
        vender(ids, [item(ids)], efectivo=8000)

    assert cantidad_de_ventas() == 0


@pytest.mark.parametrize(
    ("items", "error"),
    [
        ([], VentaSinItems),
        ([ItemDeProducto(999_999)], ProductoNoDisponible),
        ([ItemDeProducto(-1, cantidad=0)], ItemInvalido),
        ([ItemLibre("   ", 500)], ItemInvalido),
        ([ItemLibre("Baño", 0)], ItemInvalido),
    ],
    ids=["sin_items", "producto_inexistente", "cantidad_cero", "libre_sin_nombre", "libre_gratis"],
)
def test_items_invalidos(
    ids: dict[str, int], items: list[ItemPedido], error: type[Exception]
) -> None:
    with pytest.raises(error):
        vender(ids, items, efectivo=0)

    assert cantidad_de_ventas() == 0


def test_un_producto_desactivado_no_se_puede_vender(ids: dict[str, int]) -> None:
    with pytest.raises(ProductoNoDisponible, match="desactivado"):
        vender(ids, [ItemDeProducto(ids["vieja"])], efectivo=1000)


def test_el_miti_miti_es_solo_de_pizzas(ids: dict[str, int]) -> None:
    with pytest.raises(MitiMitiInvalido):
        vender(
            ids,
            [ItemMitiMiti(ids["muzza"], ids["carne"], forma=FormaDePizza.PIEDRA)],
            efectivo=5500,
        )


def test_los_pagos_tienen_que_sumar_el_total(ids: dict[str, int]) -> None:
    with pytest.raises(PagoInvalido, match=r"\$8000"):
        vender(
            ids,
            [ItemDeProducto(ids["muzza"], forma=FormaDePizza.PIEDRA)],
            efectivo=5000,
            transferencia=2000,
        )

    assert cantidad_de_ventas() == 0


def test_el_descuento_no_puede_superar_el_subtotal(ids: dict[str, int]) -> None:
    with pytest.raises(DescuentoInvalido):
        vender(
            ids,
            [ItemDeProducto(ids["muzza"], forma=FormaDePizza.PIEDRA)],
            efectivo=0,
            descuento=9000,
        )
