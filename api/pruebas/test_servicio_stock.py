"""Pruebas del servicio de stock: cargar la producción y consultar el stock."""

import pytest

from amorfi.modelos import Categoria, Rol, TipoDeMovimiento
from amorfi.repositorios import movimientos_de_stock
from amorfi.servicios.productos import (
    DatosDeProducto,
    ProductoNoEncontrado,
    crear_producto,
    modificar_producto,
)
from amorfi.servicios.stock import (
    CantidadInvalida,
    ItemDeProduccion,
    ProduccionVacia,
    ProductoDesactivado,
    ProductoSinStock,
    cargar_produccion,
    consultar_stock,
)
from amorfi.servicios.usuarios import crear_usuario


@pytest.fixture
def ids(bd: None) -> dict[str, int]:
    """Un empleado y un producto de cada tipo; devuelve sus ids."""
    empleado = crear_usuario("empleado", "Empleado", "una contraseña de prueba", Rol.EMPLEADO)

    def crear(nombre: str, categoria: Categoria, precio: int = 2200) -> int:
        return crear_producto(DatosDeProducto(nombre, categoria, precio, precio)).id

    ids = {
        "empleado": empleado.id,
        "carne": crear("Carne", Categoria.EMPANADA_COMUN),
        "humita": crear("Humita", Categoria.EMPANADA_COMUN),
        "bondiola": crear("Bondiola", Categoria.EMPANADA_ESPECIAL, 2500),
        "fatay": crear("Fatay", Categoria.FATAY, 3500),
        "flan": crear("Flan", Categoria.POSTRE, 6000),
        "muzza": crear("Muzzarella", Categoria.PIZZA, 8000),
        "coca": crear("Coca", Categoria.OTRO, 3000),
        "vieja": crear("Vieja", Categoria.EMPANADA_COMUN),
    }
    modificar_producto(ids["vieja"], activo=False)
    return ids


def producir(ids: dict[str, int], **cantidades: int) -> None:
    """Carga producción: producir(ids, carne=20, humita=10)."""
    items = [ItemDeProduccion(ids[nombre], cantidad) for nombre, cantidad in cantidades.items()]
    cargar_produccion(items, ids["empleado"])


def stock_por_nombre() -> dict[str, int]:
    return {s.producto.nombre: s.cantidad for s in consultar_stock()}


# --- Consultar ---


def test_sin_produccion_todo_esta_en_cero(ids: dict[str, int]) -> None:
    assert stock_por_nombre() == {
        "Carne": 0,
        "Humita": 0,
        "Bondiola": 0,
        "Fatay": 0,
        "Flan": 0,
    }


def test_solo_aparecen_los_productos_activos_que_llevan_stock(ids: dict[str, int]) -> None:
    nombres = stock_por_nombre()

    assert "Muzzarella" not in nombres  # pizza
    assert "Coca" not in nombres  # otro
    assert "Vieja" not in nombres  # desactivado


# --- Cargar producción ---


def test_la_produccion_suma_al_stock(ids: dict[str, int]) -> None:
    producir(ids, carne=20, humita=10, flan=4)
    producir(ids, carne=5)

    stock = stock_por_nombre()
    assert (stock["Carne"], stock["Humita"], stock["Flan"]) == (25, 10, 4)
    assert stock["Fatay"] == 0


def test_cada_item_es_un_movimiento_de_produccion(ids: dict[str, int]) -> None:
    movimientos = cargar_produccion(
        [ItemDeProduccion(ids["fatay"], 12), ItemDeProduccion(ids["bondiola"], 6)],
        ids["empleado"],
    )

    assert [(m.tipo, m.cantidad) for m in movimientos] == [
        (TipoDeMovimiento.PRODUCCION, 12),
        (TipoDeMovimiento.PRODUCCION, 6),
    ]
    assert all(m.usuario_id == ids["empleado"] and m.venta_id is None for m in movimientos)
    assert all(m.id is not None and m.creado_en is not None for m in movimientos)


@pytest.mark.parametrize(
    ("nombre", "error"),
    [
        ("muzza", ProductoSinStock),
        ("coca", ProductoSinStock),
        ("vieja", ProductoDesactivado),
    ],
)
def test_productos_que_no_se_pueden_producir(
    ids: dict[str, int], nombre: str, error: type[Exception]
) -> None:
    with pytest.raises(error):
        producir(ids, carne=10, **{nombre: 5})

    # Se controla toda la lista antes de guardar: la carne tampoco se cargó.
    assert movimientos_de_stock.stock_por_producto() == {}


def test_un_producto_que_no_existe(ids: dict[str, int]) -> None:
    with pytest.raises(ProductoNoEncontrado):
        cargar_produccion([ItemDeProduccion(99999, 5)], ids["empleado"])


@pytest.mark.parametrize("cantidad", [0, -3])
def test_cantidades_invalidas(ids: dict[str, int], cantidad: int) -> None:
    with pytest.raises(CantidadInvalida):
        producir(ids, carne=10, humita=cantidad)

    assert movimientos_de_stock.stock_por_producto() == {}


def test_una_produccion_vacia(ids: dict[str, int]) -> None:
    with pytest.raises(ProduccionVacia):
        cargar_produccion([], ids["empleado"])
