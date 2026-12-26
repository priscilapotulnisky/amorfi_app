"""Pruebas de la carga de promos: el archivo, el servicio y el comando."""

from collections import Counter

import pytest
from flask import Flask
from sqlalchemy.exc import IntegrityError

from amorfi.datos_iniciales import leer_carta, leer_promos
from amorfi.extensiones import db
from amorfi.modelos import Categoria, ComponenteDePromo, Promo
from amorfi.repositorios import promos
from amorfi.servicios.catalogo_de_promos import (
    DatosDeComponente,
    DatosDePromo,
    ProductoDeLaPromoNoEncontrado,
    cargar_promos,
)
from amorfi.servicios.productos import cargar_carta

pytestmark = pytest.mark.usefixtures("bd")


@pytest.fixture
def carta_cargada(bd: None) -> None:
    # Depende de "bd" para que la base esté lista antes de cargar la carta.
    cargar_carta(leer_carta())


def test_el_archivo_tiene_las_8_promos_y_la_docena() -> None:
    nombres = [promo.nombre for promo in leer_promos()]

    assert nombres == [f"Promo {n}" for n in range(1, 9)] + ["Docena"]


def test_la_docena_no_tiene_precio_por_transferencia() -> None:
    docena = next(p for p in leer_promos() if p.nombre == "Docena")

    assert docena.precio_transferencia is None
    assert docena.componentes == [DatosDeComponente(Categoria.EMPANADA_COMUN, 12)]


@pytest.mark.usefixtures("carta_cargada")
def test_cargar_las_promos() -> None:
    assert cargar_promos(leer_promos()) == (9, 0)

    promo_8 = promos.buscar_por_nombre("Promo 8")
    assert promo_8 is not None
    # Muzzarella, Especial (productos puntuales) y 12 empanadas comunes de cualquier gusto.
    descripcion = Counter(
        (c.producto_id is not None, c.categoria, c.cantidad) for c in promo_8.componentes
    )
    assert descripcion == {(True, None, 1): 2, (False, Categoria.EMPANADA_COMUN, 12): 1}


@pytest.mark.usefixtures("carta_cargada")
def test_cargar_dos_veces_no_duplica() -> None:
    cargar_promos(leer_promos())

    assert cargar_promos(leer_promos()) == (0, 9)
    assert len(promos.listar()) == 9


def test_sin_la_carta_avisa_y_no_carga_nada() -> None:
    with pytest.raises(ProductoDeLaPromoNoEncontrado, match="Muzzarella"):
        cargar_promos(leer_promos())

    assert promos.listar() == []


@pytest.mark.usefixtures("carta_cargada")
def test_si_falta_un_producto_no_carga_ninguna() -> None:
    datos = [
        *leer_promos(),
        DatosDePromo("Rara", 1000, 1000, [DatosDeComponente(Categoria.PIZZA, 1, "Inventada")]),
    ]

    with pytest.raises(ProductoDeLaPromoNoEncontrado, match="Inventada"):
        cargar_promos(datos)

    assert promos.listar() == []


def test_un_componente_no_puede_ser_producto_y_categoria_a_la_vez() -> None:
    promo = Promo(
        nombre="Mal armada",
        precio_efectivo=1000,
        precio_transferencia=1000,
        componentes=[ComponenteDePromo(cantidad=1)],  # ni producto ni categoría
    )

    with pytest.raises(IntegrityError):
        db.session.add(promo)
        db.session.flush()


def test_el_comando_cargar_promos(app: Flask) -> None:
    corredor = app.test_cli_runner()
    corredor.invoke(args=["cargar-carta"])

    resultado = corredor.invoke(args=["cargar-promos"])

    assert resultado.exit_code == 0
    assert "9 promos cargadas, 0 ya existían" in resultado.output


def test_el_comando_sin_la_carta_avisa(app: Flask) -> None:
    resultado = app.test_cli_runner().invoke(args=["cargar-promos"])

    assert resultado.exit_code != 0
    assert "cargar-carta" in resultado.output
