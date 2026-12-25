"""Pruebas de las reglas que la propia base impone a los productos."""

import pytest
from sqlalchemy.exc import IntegrityError

from amorfi.extensiones import db
from amorfi.modelos import Categoria, Producto

pytestmark = pytest.mark.usefixtures("bd")


def guardar(nombre: str, categoria: Categoria, efectivo: int = 8000, transf: int = 8500) -> None:
    db.session.add(
        Producto(
            nombre=nombre,
            categoria=categoria,
            precio_efectivo=efectivo,
            precio_transferencia=transf,
        )
    )
    db.session.flush()


def test_un_producto_nuevo_queda_activo() -> None:
    guardar("Muzzarella", Categoria.PIZZA)

    producto = db.session.query(Producto).one()
    assert producto.activo is True
    assert producto.descripcion is None


def test_el_mismo_nombre_puede_estar_en_dos_categorias() -> None:
    guardar("Roquefort", Categoria.PIZZA)
    guardar("Roquefort", Categoria.EMPANADA_COMUN, 2200, 2200)

    assert db.session.query(Producto).count() == 2


def test_no_se_repite_el_nombre_dentro_de_una_categoria() -> None:
    guardar("Muzzarella", Categoria.PIZZA)

    with pytest.raises(IntegrityError):
        guardar("Muzzarella", Categoria.PIZZA)


@pytest.mark.parametrize(
    ("efectivo", "transf"),
    [(0, 8500), (8000, 0), (-100, 8500)],
    ids=["efectivo", "transf", "negativo"],
)
def test_los_precios_tienen_que_ser_mayores_que_cero(efectivo: int, transf: int) -> None:
    with pytest.raises(IntegrityError):
        guardar("Muzzarella", Categoria.PIZZA, efectivo, transf)
