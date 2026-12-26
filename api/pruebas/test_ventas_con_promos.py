"""Pruebas de las ventas con promos, usando la carta y las promos reales (los JSON)."""

import pytest
from ayudantes import CONTRASENA, entrar_como, enviar
from flask.testing import FlaskClient

from amorfi.datos_iniciales import leer_carta, leer_promos
from amorfi.modelos import Categoria, FormaDePizza, MedioDePrecios, Rol, Venta
from amorfi.repositorios import productos, promos, transaccion
from amorfi.servicios.caja import abrir_caja
from amorfi.servicios.catalogo_de_promos import cargar_promos
from amorfi.servicios.precios import DescuentoInvalido
from amorfi.servicios.productos import cargar_carta
from amorfi.servicios.stock import ItemDeProduccion, cargar_produccion, consultar_stock
from amorfi.servicios.usuarios import crear_usuario
from amorfi.servicios.ventas import (
    DatosDeVenta,
    ItemDeProducto,
    ItemLibre,
    ItemMitiMiti,
    ItemPedido,
    registrar_venta,
)

EFECTIVO = MedioDePrecios.EFECTIVO
TRANSFERENCIA = MedioDePrecios.TRANSFERENCIA
CREDITO = MedioDePrecios.CREDITO


@pytest.fixture
def id_usuario(bd: None) -> int:
    """Carga la carta, las promos reales, un empleado y stock de sobra; devuelve su id."""
    cargar_carta(leer_carta())
    cargar_promos(leer_promos())
    id_empleado = crear_usuario("empleado", "Empleado", CONTRASENA, Rol.EMPLEADO).id
    cargar_produccion(
        [ItemDeProduccion(s.producto.id, 100) for s in consultar_stock()], id_empleado
    )
    abrir_caja(0, 0, id_empleado)
    return id_empleado


def id_de(nombre: str, categoria: Categoria = Categoria.PIZZA) -> int:
    producto = productos.buscar_por_nombre(categoria, nombre)
    assert producto is not None
    return producto.id


def empanadas(nombre: str, cantidad: int) -> ItemDeProducto:
    return ItemDeProducto(id_de(nombre, Categoria.EMPANADA_COMUN), cantidad)


def vender(
    id_usuario: int,
    items: list[ItemPedido],
    total: int,
    medio: MedioDePrecios = EFECTIVO,
    descuento: int = 0,
) -> Venta:
    """Vende pagando el total esperado: si el cálculo diera otro total, el pago fallaría."""
    pagos = {EFECTIVO: (total, 0, 0), TRANSFERENCIA: (0, total, 0), CREDITO: (0, 0, total)}
    efectivo, transferencia, credito = pagos[medio]
    datos = DatosDeVenta(medio, items, efectivo, transferencia, descuento, pagado_credito=credito)
    return registrar_venta(datos, id_usuario)


def promos_de(venta: Venta) -> dict[str, int]:
    return {promo.nombre: promo.veces for promo in venta.promos_aplicadas}


def test_una_promo_se_aplica_sola(id_usuario: int) -> None:
    venta = vender(
        id_usuario,
        [
            ItemDeProducto(id_de("Muzzarella"), 2, forma=FormaDePizza.PIEDRA),
            ItemDeProducto(id_de("Especial"), forma=FormaDePizza.PIEDRA),
        ],
        total=22500,
    )

    assert (venta.subtotal, venta.descuento_promos, venta.total) == (25000, 2500, 22500)
    assert promos_de(venta) == {"Promo 1": 1}
    assert venta.promos_aplicadas[0].ahorro == 2500


def test_elige_la_combinacion_mas_barata(id_usuario: int) -> None:
    # 3 Muzzarella + Especial + Fugazzeta: Promo 1 + dos sueltas = 39000
    items: list[ItemPedido] = [
        ItemDeProducto(id_de("Muzzarella"), 3, forma=FormaDePizza.PIEDRA),
        ItemDeProducto(id_de("Especial"), forma=FormaDePizza.PIEDRA),
        ItemDeProducto(id_de("Fugazzeta"), forma=FormaDePizza.PIEDRA),
    ]

    venta = vender(id_usuario, items, total=39000)

    assert promos_de(venta) == {"Promo 1": 1}


def test_las_empanadas_comunes_se_mezclan(id_usuario: int) -> None:
    # Muzzarella + 18 comunes de distintos gustos: Promo 7 + Docena = 44500
    items: list[ItemPedido] = [
        ItemDeProducto(id_de("Muzzarella"), forma=FormaDePizza.PIEDRA),
        empanadas("Carne", 10),
        empanadas("Pollo", 5),
        empanadas("Humita", 3),
    ]

    venta = vender(id_usuario, items, total=44500)

    assert promos_de(venta) == {"Promo 7": 1, "Docena": 1}


def test_las_empanadas_especiales_no_entran_en_la_docena(id_usuario: int) -> None:
    especial = ItemDeProducto(id_de("Bondiola", Categoria.EMPANADA_ESPECIAL), 12)

    venta = vender(id_usuario, [especial], total=12 * 2500)

    assert venta.promos_aplicadas == []


def test_por_transferencia_no_hay_docena(id_usuario: int) -> None:
    venta = vender(id_usuario, [empanadas("Carne", 12)], total=12 * 2200, medio=TRANSFERENCIA)

    assert venta.promos_aplicadas == []


def test_por_transferencia_se_usa_el_precio_de_transferencia_de_la_promo(
    id_usuario: int,
) -> None:
    items: list[ItemPedido] = [
        ItemDeProducto(id_de("Muzzarella"), 2, forma=FormaDePizza.PIEDRA),
        ItemDeProducto(id_de("Especial"), forma=FormaDePizza.PIEDRA),
    ]

    venta = vender(id_usuario, items, total=23500, medio=TRANSFERENCIA)

    assert promos_de(venta) == {"Promo 1": 1}


def test_con_credito_la_promo_lleva_el_recargo(id_usuario: int) -> None:
    items: list[ItemPedido] = [
        ItemDeProducto(id_de("Muzzarella"), 2, forma=FormaDePizza.PIEDRA),
        ItemDeProducto(id_de("Especial"), forma=FormaDePizza.PIEDRA),
    ]

    # Promo 1: $23500 por transferencia + 10% = $25850.
    venta = vender(id_usuario, items, total=25850, medio=CREDITO)

    assert promos_de(venta) == {"Promo 1": 1}


def test_con_credito_no_hay_docena(id_usuario: int) -> None:
    venta = vender(id_usuario, [empanadas("Carne", 12)], total=12 * 2420, medio=CREDITO)

    assert venta.promos_aplicadas == []


def test_el_miti_miti_y_los_items_libres_no_entran_en_promos(id_usuario: int) -> None:
    items: list[ItemPedido] = [
        ItemMitiMiti(id_de("Muzzarella"), id_de("Muzzarella"), forma=FormaDePizza.PIEDRA),  # 8000
        ItemMitiMiti(
            id_de("Muzzarella"), id_de("Especial"), forma=FormaDePizza.PIEDRA
        ),  # 4000 + 4500 = 8500
        ItemLibre("Muzzarella de regalo", 8000),
    ]

    venta = vender(id_usuario, items, total=24500)

    assert venta.promos_aplicadas == []


def test_una_promo_desactivada_no_se_aplica(id_usuario: int) -> None:
    promo_1 = promos.buscar_por_nombre("Promo 1")
    assert promo_1 is not None
    promo_1.activo = False
    transaccion.confirmar()

    venta = vender(
        id_usuario,
        [
            ItemDeProducto(id_de("Muzzarella"), 2, forma=FormaDePizza.PIEDRA),
            ItemDeProducto(id_de("Especial"), forma=FormaDePizza.PIEDRA),
        ],
        total=25000,
    )

    assert venta.promos_aplicadas == []


def test_el_descuento_manual_va_despues_de_las_promos(id_usuario: int) -> None:
    items: list[ItemPedido] = [
        ItemDeProducto(id_de("Muzzarella"), 2, forma=FormaDePizza.PIEDRA),
        ItemDeProducto(id_de("Especial"), forma=FormaDePizza.PIEDRA),
    ]

    venta = vender(id_usuario, items, total=22000, descuento=500)

    assert (venta.subtotal, venta.descuento_promos, venta.descuento) == (25000, 2500, 500)


def test_el_descuento_manual_no_puede_superar_lo_que_queda(id_usuario: int) -> None:
    items: list[ItemPedido] = [
        ItemDeProducto(id_de("Muzzarella"), 2, forma=FormaDePizza.PIEDRA),
        ItemDeProducto(id_de("Especial"), forma=FormaDePizza.PIEDRA),
    ]

    with pytest.raises(DescuentoInvalido):
        vender(id_usuario, items, total=0, descuento=23000)  # quedan 22500


def test_la_respuesta_incluye_las_promos(id_usuario: int, cliente: FlaskClient) -> None:
    entrar_como(cliente, "empleado")
    venta = {
        "medio_de_precios": "efectivo",
        "items": [
            {
                "tipo": "producto",
                "producto_id": id_de("Muzzarella"),
                "cantidad": 2,
                "forma": "piedra",
            },
            {"tipo": "producto", "producto_id": id_de("Especial"), "forma": "piedra"},
        ],
        "pagado_efectivo": 22500,
        "pagado_transferencia": 0,
    }

    datos = enviar(cliente, "POST", "/api/ventas", venta).get_json()

    assert datos["descuento_promos"] == 2500
    assert datos["promos_aplicadas"] == [
        {
            "promo_id": datos["promos_aplicadas"][0]["promo_id"],
            "nombre": "Promo 1",
            "veces": 1,
            "ahorro": 2500,
        }
    ]
