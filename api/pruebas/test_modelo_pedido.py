"""Pruebas de las reglas que la propia base impone a los pedidos, sus ítems y su stock."""

from datetime import UTC, datetime
from typing import Any

import pytest
from sqlalchemy.exc import IntegrityError

from amorfi.extensiones import db
from amorfi.modelos import (
    Caja,
    Categoria,
    FormaDePizza,
    ItemDePedido,
    MedioDePrecios,
    MovimientoDeStock,
    Pedido,
    Producto,
    Rol,
    TipoDeItem,
    TipoDeMovimiento,
    Usuario,
    Venta,
)

pytestmark = pytest.mark.usefixtures("bd")

AHORA = datetime(2026, 12, 26, 20, 0, tzinfo=UTC)


@pytest.fixture
def ids() -> dict[str, int]:
    """Un usuario, una pizza y una empanada guardados en la base; devuelve sus ids."""
    usuario = Usuario(nombre_usuario="ana", nombre="Ana", hash_contrasena="x", rol=Rol.EMPLEADO)
    muzza = Producto(
        nombre="Muzzarella",
        categoria=Categoria.PIZZA,
        precio_efectivo=8000,
        precio_transferencia=8500,
    )
    carne = Producto(
        nombre="Carne",
        categoria=Categoria.EMPANADA_COMUN,
        precio_efectivo=2200,
        precio_transferencia=2200,
    )
    db.session.add_all([usuario, muzza, carne])
    db.session.flush()
    return {"usuario": usuario.id, "muzza": muzza.id, "carne": carne.id}


def guardar[Modelo](objeto: Modelo) -> Modelo:
    db.session.add(objeto)
    db.session.flush()
    return objeto


def pedido(ids: dict[str, int], items: list[ItemDePedido] | None = None, **datos: Any) -> Pedido:
    return guardar(Pedido(usuario_id=ids["usuario"], items=items or [], **datos))


def una_venta(ids: dict[str, int]) -> Venta:
    """Una venta cualquiera (para el pedido cobrado)."""
    caja = guardar(Caja(abierta_por_id=ids["usuario"], efectivo_inicial=0, transferencia_inicial=0))
    return guardar(
        Venta(
            usuario_id=ids["usuario"],
            caja_id=caja.id,
            medio_de_precios=MedioDePrecios.EFECTIVO,
            subtotal=0,
            total=0,
            pagado_efectivo=0,
            pagado_transferencia=0,
        )
    )


# --- Lo que se guarda bien ---


def test_un_pedido_con_sus_tres_tipos_de_item(ids: dict[str, int]) -> None:
    guardado = pedido(
        ids,
        [
            ItemDePedido(
                tipo=TipoDeItem.PRODUCTO,
                producto_id=ids["muzza"],
                forma=FormaDePizza.PIEDRA,
                cantidad=2,
            ),
            ItemDePedido(tipo=TipoDeItem.PRODUCTO, producto_id=ids["carne"], cantidad=6),
            ItemDePedido(tipo=TipoDeItem.LIBRE, nombre="Baño", precio=500, cantidad=1),
        ],
        cliente="Juan",
    )

    assert guardado.creado_en is not None
    assert guardado.pendiente
    assert [item.cantidad for item in guardado.items] == [2, 6, 1]


def test_cobrado_o_cancelado_ya_no_esta_pendiente(ids: dict[str, int]) -> None:
    cobrado = pedido(ids, cobrado_en=AHORA, venta_id=una_venta(ids).id)
    cancelado = pedido(ids, cancelado_en=AHORA, cancelado_por_id=ids["usuario"])

    assert not cobrado.pendiente
    assert not cancelado.pendiente


# --- Lo que la base rechaza ---


@pytest.mark.parametrize(
    "datos",
    [
        {"tipo": TipoDeItem.LIBRE, "precio": 500},  # libre sin nombre
        {"tipo": TipoDeItem.LIBRE, "nombre": "Baño"},  # libre sin precio
        {"tipo": TipoDeItem.LIBRE, "nombre": "Baño", "precio": 0},  # libre gratis
        {"tipo": TipoDeItem.PRODUCTO, "producto": "carne", "nombre": "Otra"},  # nombre de más
        {"tipo": TipoDeItem.PRODUCTO, "producto": "carne", "cantidad": 0},
        {"tipo": TipoDeItem.MITI_MITI, "producto": "muzza"},  # miti miti con una sola mitad
        {"tipo": TipoDeItem.LIBRE, "nombre": "Baño", "precio": 500, "forma": FormaDePizza.MOLDE},
    ],
    ids=[
        "libre_sin_nombre",
        "libre_sin_precio",
        "libre_gratis",
        "producto_con_nombre",
        "cantidad_cero",
        "miti_incompleto",
        "libre_con_forma",
    ],
)
def test_items_que_la_base_rechaza(ids: dict[str, int], datos: dict[str, Any]) -> None:
    if "producto" in datos:
        datos["producto_id"] = ids[datos.pop("producto")]
    datos.setdefault("cantidad", 1)

    with pytest.raises(IntegrityError):
        pedido(ids, [ItemDePedido(**datos)])


@pytest.mark.parametrize(
    "datos",
    [
        {"cobrado_en": AHORA},  # cobrado sin venta
        {"cancelado_en": AHORA},  # cancelado sin quién
        {"cancelado_por_id": "usuario"},  # quién, sin cuándo
    ],
    ids=["cobrado_sin_venta", "cancelado_sin_quien", "quien_sin_cuando"],
)
def test_cobro_y_cancelacion_van_completos(ids: dict[str, int], datos: dict[str, Any]) -> None:
    if datos.get("cancelado_por_id") == "usuario":
        datos["cancelado_por_id"] = ids["usuario"]

    with pytest.raises(IntegrityError):
        pedido(ids, **datos)


def test_no_puede_estar_cobrado_y_cancelado(ids: dict[str, int]) -> None:
    with pytest.raises(IntegrityError):
        pedido(
            ids,
            cobrado_en=AHORA,
            venta_id=una_venta(ids).id,
            cancelado_en=AHORA,
            cancelado_por_id=ids["usuario"],
        )


def test_una_venta_sale_de_un_solo_pedido(ids: dict[str, int]) -> None:
    venta = una_venta(ids)
    pedido(ids, cobrado_en=AHORA, venta_id=venta.id)

    with pytest.raises(IntegrityError):
        pedido(ids, cobrado_en=AHORA, venta_id=venta.id)


# --- Los movimientos de stock de los pedidos ---


def movimiento(ids: dict[str, int], **datos: Any) -> MovimientoDeStock:
    return guardar(MovimientoDeStock(producto_id=ids["carne"], usuario_id=ids["usuario"], **datos))


def test_la_reserva_resta_y_la_liberacion_suma(ids: dict[str, int]) -> None:
    id_pedido = pedido(ids).id

    reserva = movimiento(ids, tipo=TipoDeMovimiento.PEDIDO, cantidad=-6, pedido_id=id_pedido)
    liberacion = movimiento(ids, tipo=TipoDeMovimiento.LIBERACION, cantidad=6, pedido_id=id_pedido)

    assert [reserva.cantidad, liberacion.cantidad] == [-6, 6]


@pytest.mark.parametrize(
    "datos",
    [
        {"tipo": TipoDeMovimiento.PEDIDO, "cantidad": 6, "pedido": True},  # reserva que suma
        {
            "tipo": TipoDeMovimiento.LIBERACION,
            "cantidad": -6,
            "pedido": True,
        },  # liberación que resta
        {"tipo": TipoDeMovimiento.PEDIDO, "cantidad": -6},  # reserva sin pedido
        {
            "tipo": TipoDeMovimiento.PRODUCCION,
            "cantidad": 6,
            "pedido": True,
        },  # producción con pedido
    ],
    ids=["reserva_positiva", "liberacion_negativa", "reserva_sin_pedido", "produccion_con_pedido"],
)
def test_movimientos_de_pedidos_que_la_base_rechaza(
    ids: dict[str, int], datos: dict[str, Any]
) -> None:
    if datos.pop("pedido", False):
        datos["pedido_id"] = pedido(ids).id

    with pytest.raises(IntegrityError):
        movimiento(ids, **datos)
