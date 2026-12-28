"""Pruebas de las reglas que la propia base impone a las salidas de stock y sus movimientos."""

from datetime import UTC, datetime
from typing import Any

import pytest
from sqlalchemy.exc import IntegrityError

from amorfi.extensiones import db
from amorfi.modelos import (
    Categoria,
    MotivoDeSalida,
    MovimientoDeStock,
    Producto,
    Rol,
    SalidaDeStock,
    TipoDeMovimiento,
    Usuario,
)

pytestmark = pytest.mark.usefixtures("bd")

AHORA = datetime(2026, 12, 28, 20, 0, tzinfo=UTC)


@pytest.fixture
def ids() -> dict[str, int]:
    """Un usuario y una empanada guardados en la base; devuelve sus ids."""
    usuario = Usuario(nombre_usuario="ana", nombre="Ana", hash_contrasena="x", rol=Rol.EMPLEADO)
    empanada = Producto(
        nombre="Carne",
        categoria=Categoria.EMPANADA_COMUN,
        precio_efectivo=2200,
        precio_transferencia=2200,
    )
    db.session.add_all([usuario, empanada])
    db.session.flush()
    return {"usuario": usuario.id, "producto": empanada.id}


def salida(ids: dict[str, int], **datos: Any) -> SalidaDeStock:
    """Guarda una salida (por defecto, un regalo sin nota)."""
    nueva = SalidaDeStock(usuario_id=ids["usuario"], **({"motivo": MotivoDeSalida.REGALO} | datos))
    db.session.add(nueva)
    db.session.flush()
    return nueva


def movimiento(ids: dict[str, int], **datos: Any) -> MovimientoDeStock:
    nuevo = MovimientoDeStock(producto_id=ids["producto"], usuario_id=ids["usuario"], **datos)
    db.session.add(nuevo)
    db.session.flush()
    return nuevo


def test_se_guarda_con_sus_movimientos(ids: dict[str, int]) -> None:
    regalo = salida(ids, nota="A Juan, por la demora")
    resta = movimiento(ids, tipo=TipoDeMovimiento.SALIDA, cantidad=-2, salida_id=regalo.id)
    devuelve = movimiento(ids, tipo=TipoDeMovimiento.DEVOLUCION, cantidad=2, salida_id=regalo.id)

    db.session.refresh(regalo)
    assert regalo.movimientos == [resta, devuelve]
    assert regalo.creado_en is not None
    assert regalo.nota == "A Juan, por la demora"
    assert not regalo.anulado


def test_consumo_del_personal_y_anulada(ids: dict[str, int]) -> None:
    anulada = salida(
        ids,
        motivo=MotivoDeSalida.CONSUMO_PERSONAL,
        anulado_en=AHORA,
        anulado_por_id=ids["usuario"],
    )

    assert anulada.anulado
    assert anulada.motivo is MotivoDeSalida.CONSUMO_PERSONAL


@pytest.mark.parametrize(
    "datos",
    [
        {"anulado_en": AHORA},  # falta quién
        {"anulado_por_id": "usuario"},  # falta cuándo
    ],
    ids=["anulada_sin_quien", "anulada_sin_cuando"],
)
def test_la_base_rechaza_una_anulacion_a_medias(ids: dict[str, int], datos: dict[str, Any]) -> None:
    if datos.get("anulado_por_id") == "usuario":
        datos = {"anulado_por_id": ids["usuario"]}

    with pytest.raises(IntegrityError):
        salida(ids, **datos)


@pytest.mark.parametrize(
    ("tipo", "cantidad", "con_salida"),
    [
        (TipoDeMovimiento.SALIDA, 2, True),  # la salida resta
        (TipoDeMovimiento.DEVOLUCION, -2, True),  # la devolución suma
        (TipoDeMovimiento.SALIDA, -2, False),  # sin decir de qué salida es
        (TipoDeMovimiento.DEVOLUCION, 2, False),
        (TipoDeMovimiento.PRODUCCION, 2, True),  # la producción no es de ninguna salida
    ],
    ids=[
        "salida_positiva",
        "devolucion_negativa",
        "salida_sin_salida",
        "devolucion_sin_salida",
        "produccion_con_salida",
    ],
)
def test_la_base_rechaza_movimientos_que_no_cierran(
    ids: dict[str, int], tipo: TipoDeMovimiento, cantidad: int, con_salida: bool
) -> None:
    regalo = salida(ids)

    with pytest.raises(IntegrityError):
        movimiento(ids, tipo=tipo, cantidad=cantidad, salida_id=regalo.id if con_salida else None)
