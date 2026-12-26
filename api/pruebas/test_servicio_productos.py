"""Pruebas del servicio de productos y de la carga de la carta."""

from collections import Counter
from pathlib import Path

import pytest
from flask import Flask
from pydantic import ValidationError

from amorfi.datos_iniciales import leer_carta
from amorfi.modelos import Categoria
from amorfi.repositorios import productos
from amorfi.servicios.productos import (
    DatosDeProducto,
    PrecioInvalido,
    ProductoRepetido,
    cargar_carta,
    crear_producto,
)

pytestmark = pytest.mark.usefixtures("bd")

CARTA = leer_carta()

MUZZARELLA = DatosDeProducto("Muzzarella", Categoria.PIZZA, 8000, 8500, "salsa, muzzarella")


# --- Crear ---


def test_crear_producto() -> None:
    producto = crear_producto(MUZZARELLA)

    assert producto.id is not None
    assert producto.nombre == "Muzzarella"
    assert producto.precio_efectivo == 8000
    assert producto.precio_transferencia == 8500
    assert producto.activo is True


def test_crear_saca_los_espacios_de_los_bordes() -> None:
    producto = crear_producto(DatosDeProducto("  Fugazzeta ", Categoria.PIZZA, 8500, 9000, " "))

    assert producto.nombre == "Fugazzeta"
    assert producto.descripcion is None


def test_no_se_repite_el_nombre_en_la_categoria_aunque_cambien_mayusculas() -> None:
    crear_producto(MUZZARELLA)

    with pytest.raises(ProductoRepetido):
        crear_producto(DatosDeProducto("MUZZARELLA", Categoria.PIZZA, 8000, 8500))


def test_el_mismo_nombre_puede_estar_en_otra_categoria() -> None:
    crear_producto(DatosDeProducto("Roquefort", Categoria.PIZZA, 9500, 10000))

    assert crear_producto(DatosDeProducto("Roquefort", Categoria.EMPANADA_COMUN, 2200, 2200))


@pytest.mark.parametrize(("efectivo", "transferencia"), [(0, 8500), (8000, -1)])
def test_rechaza_precios_que_no_son_positivos(efectivo: int, transferencia: int) -> None:
    with pytest.raises(PrecioInvalido):
        crear_producto(DatosDeProducto("Muzzarella", Categoria.PIZZA, efectivo, transferencia))


# --- La carta ---


def test_la_carta_tiene_todos_los_productos() -> None:
    por_categoria = Counter(producto.categoria for producto in CARTA)

    assert por_categoria == {
        Categoria.PIZZA: 21,
        Categoria.EMPANADA_COMUN: 15,
        Categoria.EMPANADA_ESPECIAL: 3,
        Categoria.FATAY: 1,
        Categoria.POSTRE: 7,
    }


def test_la_carta_no_repite_nombres_en_una_categoria() -> None:
    claves = [(producto.categoria, producto.nombre.lower()) for producto in CARTA]

    assert len(claves) == len(set(claves))


def test_cargar_la_carta() -> None:
    assert cargar_carta(CARTA) == (47, 0)
    assert len(productos.listar()) == 47


def test_cargar_la_carta_dos_veces_no_duplica() -> None:
    cargar_carta(CARTA)

    assert cargar_carta(CARTA) == (0, 47)
    assert len(productos.listar()) == 47


def test_el_comando_cargar_carta(app: Flask) -> None:
    resultado = app.test_cli_runner().invoke(args=["cargar-carta"])

    assert resultado.exit_code == 0
    assert "47 productos cargados, 0 ya existían" in resultado.output


def test_un_archivo_de_carta_con_errores_no_se_carga(tmp_path: Path) -> None:
    archivo = tmp_path / "carta.json"
    archivo.write_text(
        '{"nota": "", "productos": [{"nombre": "Muzza", "categoria": "pizza",'
        ' "precio_efectivo": "8000", "precio_transferencia": 8500}]}',
        encoding="utf-8",
    )

    with pytest.raises(ValidationError, match="precio_efectivo"):
        leer_carta(archivo)
