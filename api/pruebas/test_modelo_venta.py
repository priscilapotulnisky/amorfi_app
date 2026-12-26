"""Pruebas de las reglas que la propia base impone a las ventas y sus ítems."""

from datetime import UTC, datetime
from typing import Any

import pytest
from sqlalchemy.exc import IntegrityError

from amorfi.extensiones import db
from amorfi.modelos import (
    Caja,
    Categoria,
    ItemDeVenta,
    MedioDePrecios,
    Producto,
    Rol,
    TipoDeItem,
    Usuario,
    Venta,
)

pytestmark = pytest.mark.usefixtures("bd")


@pytest.fixture
def ids() -> dict[str, int]:
    """Un usuario y dos pizzas guardados en la base; devuelve sus ids."""
    usuario = Usuario(nombre_usuario="ana", nombre="Ana", hash_contrasena="x", rol=Rol.EMPLEADO)
    muzza = Producto(
        nombre="Muzzarella",
        categoria=Categoria.PIZZA,
        precio_efectivo=8000,
        precio_transferencia=8500,
    )
    fugazzeta = Producto(
        nombre="Fugazzeta",
        categoria=Categoria.PIZZA,
        precio_efectivo=8500,
        precio_transferencia=9000,
    )
    db.session.add_all([usuario, muzza, fugazzeta])
    db.session.flush()
    caja = Caja(abierta_por_id=usuario.id, efectivo_inicial=0, transferencia_inicial=0)
    db.session.add(caja)
    db.session.flush()
    return {"usuario": usuario.id, "muzza": muzza.id, "fugazzeta": fugazzeta.id, "caja": caja.id}


def guardar_venta(ids: dict[str, int], items: list[ItemDeVenta], **cambios: Any) -> Venta:
    """Guarda una venta cobrada en efectivo; por defecto, con las cuentas bien hechas."""
    subtotal = sum(item.subtotal for item in items)
    datos: dict[str, Any] = {
        "usuario_id": ids["usuario"],
        "caja_id": ids["caja"],
        "medio_de_precios": MedioDePrecios.EFECTIVO,
        "subtotal": subtotal,
        "total": subtotal,
        "pagado_efectivo": subtotal,
        "pagado_transferencia": 0,
        **cambios,
    }
    venta = Venta(items=items, **datos)
    db.session.add(venta)
    db.session.flush()
    return venta


def item(tipo: TipoDeItem, precio: int = 8000, cantidad: int = 1, **datos: Any) -> ItemDeVenta:
    return ItemDeVenta(
        tipo=tipo,
        nombre=datos.pop("nombre", "Algo"),
        cantidad=cantidad,
        precio_unitario=precio,
        subtotal=datos.pop("subtotal", precio * cantidad),
        **datos,
    )


def test_una_venta_bien_hecha_se_guarda_con_sus_items(ids: dict[str, int]) -> None:
    venta = guardar_venta(
        ids,
        [
            item(TipoDeItem.PRODUCTO, 8000, 2, producto_id=ids["muzza"]),
            item(
                TipoDeItem.MITI_MITI,
                8500,
                producto_id=ids["muzza"],
                segundo_producto_id=ids["fugazzeta"],
            ),
            item(TipoDeItem.LIBRE, 500, nombre="Baño"),
        ],
        descuento=500,
        total=24500,
        pagado_efectivo=20000,
        pagado_transferencia=4500,
    )

    assert venta.subtotal == 25000
    assert [i.nombre for i in venta.items] == ["Algo", "Algo", "Baño"]
    assert venta.descuento_promos == 0
    assert venta.anulada is False


@pytest.mark.parametrize(
    "cambios",
    [
        {"total": 7000},  # el total no es subtotal - descuentos
        {"pagado_efectivo": 5000},  # los pagos no suman el total
        {"descuento": 9000, "total": -1000, "pagado_efectivo": -1000},  # total negativo
        {"anulada_en": datetime.now(UTC)},  # anulada sin decir quién
    ],
    ids=["total", "pagos", "negativo", "anulacion_incompleta"],
)
def test_la_base_rechaza_una_venta_con_las_cuentas_mal(
    ids: dict[str, int], cambios: dict[str, Any]
) -> None:
    with pytest.raises(IntegrityError):
        guardar_venta(ids, [item(TipoDeItem.PRODUCTO, producto_id=ids["muzza"])], **cambios)


@pytest.mark.parametrize(
    "datos_del_item",
    [
        {"tipo": TipoDeItem.PRODUCTO},  # producto sin producto
        {"tipo": TipoDeItem.MITI_MITI, "producto": "muzza"},  # miti miti con una sola mitad
        {"tipo": TipoDeItem.LIBRE, "producto": "muzza"},  # libre con producto
        {"tipo": TipoDeItem.PRODUCTO, "producto": "muzza", "cantidad": 0},
        {"tipo": TipoDeItem.PRODUCTO, "producto": "muzza", "subtotal": 1},
    ],
    ids=["producto_sin_producto", "miti_incompleto", "libre_con_producto", "cantidad", "subtotal"],
)
def test_la_base_rechaza_un_item_inconsistente(
    ids: dict[str, int], datos_del_item: dict[str, Any]
) -> None:
    datos = dict(datos_del_item)
    tipo = datos.pop("tipo")
    if "producto" in datos:
        datos["producto_id"] = ids[datos.pop("producto")]
    with pytest.raises(IntegrityError):
        guardar_venta(ids, [item(tipo, **datos)])
