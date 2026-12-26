"""Pruebas del resumen de unidades vendidas por producto."""

from datetime import UTC, date, datetime

import pytest
from ayudantes import CONTRASENA, entrar_como
from flask.testing import FlaskClient

from amorfi.extensiones import db
from amorfi.modelos import Categoria, FormaDePizza, MedioDePrecios, Rol, TipoDeItem
from amorfi.repositorios.ventas import ItemsVendidos
from amorfi.servicios.caja import abrir_caja
from amorfi.servicios.historial import resumen_por_producto, sumar_por_producto
from amorfi.servicios.productos import DatosDeProducto, crear_producto
from amorfi.servicios.stock import ItemDeProduccion, cargar_produccion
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

PIZZA = Categoria.PIZZA
NOMBRES = {1: ("Muzzarella", PIZZA), 2: ("Fugazzeta", PIZZA), 3: ("Napolitana", PIZZA)}


def fila(
    tipo: TipoDeItem,
    cantidad: int,
    importe: int,
    producto: int | None = None,
    segundo: int | None = None,
    nombre: str = "",
    forma: FormaDePizza | None = None,
) -> ItemsVendidos:
    return ItemsVendidos(tipo, producto, segundo, nombre, cantidad, importe, forma)


PIEDRA, MOLDE = FormaDePizza.PIEDRA, FormaDePizza.MOLDE


# --- La regla pura (sin base de datos) ---


def test_suma_los_productos() -> None:
    lineas = sumar_por_producto(
        [fila(TipoDeItem.PRODUCTO, 3, 24000, 1), fila(TipoDeItem.PRODUCTO, 1, 8500, 2)], NOMBRES
    )

    assert [(x.nombre, x.unidades, x.importe) for x in lineas] == [
        ("Muzzarella", 3, 24000),
        ("Fugazzeta", 1, 8500),
    ]


def test_el_miti_miti_es_media_pizza_de_cada_gusto() -> None:
    lineas = sumar_por_producto(
        [
            fila(TipoDeItem.PRODUCTO, 2, 16000, 1),
            fila(TipoDeItem.MITI_MITI, 1, 9000, 1, 2),  # Muzzarella / Fugazzeta
        ],
        NOMBRES,
    )

    assert [(x.nombre, x.unidades, x.importe) for x in lineas] == [
        ("Muzzarella", 2.5, 16000 + 4500),
        ("Fugazzeta", 0.5, 4500),
    ]


def test_las_pizzas_se_separan_por_forma() -> None:
    lineas = sumar_por_producto(
        [
            fila(TipoDeItem.PRODUCTO, 3, 24000, 1, forma=PIEDRA),
            fila(TipoDeItem.PRODUCTO, 1, 8000, 1, forma=MOLDE),
            fila(TipoDeItem.MITI_MITI, 1, 9000, 1, 2, forma=MOLDE),  # Muzzarella / Fugazzeta
        ],
        NOMBRES,
    )

    assert [(x.nombre, x.forma, x.unidades) for x in lineas] == [
        ("Muzzarella", PIEDRA, 3),
        ("Muzzarella", MOLDE, 1.5),
        ("Fugazzeta", MOLDE, 0.5),
    ]


def test_un_importe_impar_no_pierde_plata() -> None:
    lineas = sumar_por_producto([fila(TipoDeItem.MITI_MITI, 1, 9001, 1, 2)], NOMBRES)

    assert sum(x.importe for x in lineas) == 9001


def test_los_items_libres_se_juntan_por_nombre() -> None:
    lineas = sumar_por_producto(
        [
            fila(TipoDeItem.LIBRE, 1, 500, nombre="Baño"),
            fila(TipoDeItem.LIBRE, 2, 1000, nombre="Baño"),
        ],
        NOMBRES,
    )

    assert len(lineas) == 1
    assert (lineas[0].producto_id, lineas[0].categoria) == (None, None)
    assert (lineas[0].nombre, lineas[0].unidades, lineas[0].importe) == ("Baño", 3, 1500)


def test_de_mas_a_menos_vendido_y_despues_por_nombre() -> None:
    lineas = sumar_por_producto(
        [
            fila(TipoDeItem.PRODUCTO, 1, 8000, 3),
            fila(TipoDeItem.PRODUCTO, 5, 40000, 2),
            fila(TipoDeItem.PRODUCTO, 1, 8000, 1),
        ],
        NOMBRES,
    )

    assert [x.nombre for x in lineas] == ["Fugazzeta", "Muzzarella", "Napolitana"]


def test_sin_ventas_no_hay_lineas() -> None:
    assert sumar_por_producto([], NOMBRES) == []


# --- Con la base ---


@pytest.fixture
def ids(bd: None) -> dict[str, int]:
    """Admin, empleado, dos pizzas y empanadas con stock; caja abierta."""
    crear_usuario("admin", "Admin", CONTRASENA, Rol.ADMINISTRADOR)
    empleado = crear_usuario("empleado", "Empleado", CONTRASENA, Rol.EMPLEADO)
    muzza = crear_producto(DatosDeProducto("Muzzarella", PIZZA, 8000, 8500))
    fuga = crear_producto(DatosDeProducto("Fugazzeta", PIZZA, 9000, 9500))
    carne = crear_producto(DatosDeProducto("Carne", Categoria.EMPANADA_COMUN, 2200, 2200))
    cargar_produccion([ItemDeProduccion(carne.id, 100)], empleado.id)
    abrir_caja(0, 0, empleado.id)
    return {"usuario": empleado.id, "muzza": muzza.id, "fuga": fuga.id, "carne": carne.id}


def vender(ids: dict[str, int], items: list[ItemPedido], total: int, el: datetime) -> int:
    venta = registrar_venta(DatosDeVenta(MedioDePrecios.EFECTIVO, items, total, 0), ids["usuario"])
    venta.creada_en = el
    db.session.commit()
    return venta.id


def test_el_resumen_de_un_periodo(ids: dict[str, int]) -> None:
    dia_10 = datetime(2026, 12, 10, 21, 0, tzinfo=UTC)  # 18:00 en Argentina
    vender(
        ids,
        [
            ItemDeProducto(ids["muzza"], 2, forma=FormaDePizza.PIEDRA),
            ItemDeProducto(ids["carne"], 6),
        ],
        29200,
        dia_10,
    )
    vender(
        ids,
        [
            ItemMitiMiti(ids["muzza"], ids["fuga"], forma=FormaDePizza.MOLDE),
            ItemLibre("Baño", 500),
        ],
        9000,  # miti: (4000 + 4500) = 8500 -> 8500; + 500
        dia_10,
    )
    anulada = vender(
        ids, [ItemDeProducto(ids["fuga"], 10, forma=FormaDePizza.PIEDRA)], 90000, dia_10
    )
    anular_venta(anulada, ids["usuario"])
    vender(ids, [ItemDeProducto(ids["carne"], 50)], 110000, datetime(2026, 12, 20, tzinfo=UTC))

    lineas = resumen_por_producto(date(2026, 12, 10), date(2026, 12, 10))

    assert [(x.nombre, x.forma, x.unidades, x.importe) for x in lineas] == [
        ("Carne", None, 6, 13200),
        ("Muzzarella", PIEDRA, 2, 16000),
        ("Baño", None, 1, 500),
        ("Fugazzeta", MOLDE, 0.5, 4250),  # la anulada (10 Fugazzeta) no cuenta
        ("Muzzarella", MOLDE, 0.5, 4250),
    ]


def test_la_ruta_es_solo_del_administrador(cliente: FlaskClient, ids: dict[str, int]) -> None:
    vender(
        ids,
        [ItemDeProducto(ids["muzza"], forma=FormaDePizza.PIEDRA)],
        8000,
        datetime(2026, 12, 10, 21, tzinfo=UTC),
    )

    entrar_como(cliente, "empleado")
    assert cliente.get("/api/resumen/productos").status_code == 403

    entrar_como(cliente, "admin")
    respuesta = cliente.get("/api/resumen/productos?desde=2026-12-10&hasta=2026-12-10")
    assert respuesta.status_code == 200
    assert respuesta.get_json() == [
        {
            "producto_id": ids["muzza"],
            "nombre": "Muzzarella",
            "categoria": "pizza",
            "forma": "piedra",
            "unidades": 1.0,
            "importe": 8000,
        }
    ]


@pytest.mark.parametrize(
    "consulta", ["desde=2026-12-11&hasta=2026-12-10", "desde=ayer", "pagina=1"]
)
def test_filtros_invalidos(cliente: FlaskClient, ids: dict[str, int], consulta: str) -> None:
    entrar_como(cliente, "admin")

    assert cliente.get(f"/api/resumen/productos?{consulta}").status_code == 400
