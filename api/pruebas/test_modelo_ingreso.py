"""Pruebas de las reglas que la propia base impone a los ingresos de la caja."""

from datetime import UTC, datetime
from typing import Any

import pytest
from sqlalchemy.exc import IntegrityError

from amorfi.extensiones import db
from amorfi.modelos import Caja, Ingreso, MedioDePago, Rol, Usuario

pytestmark = pytest.mark.usefixtures("bd")

AHORA = datetime(2026, 12, 27, 20, 0, tzinfo=UTC)


@pytest.fixture
def ids() -> dict[str, int]:
    """Un usuario y una caja abierta guardados en la base; devuelve sus ids."""
    usuario = Usuario(nombre_usuario="ana", nombre="Ana", hash_contrasena="x", rol=Rol.EMPLEADO)
    db.session.add(usuario)
    db.session.flush()
    caja = Caja(abierta_por_id=usuario.id, efectivo_inicial=10000, transferencia_inicial=0)
    db.session.add(caja)
    db.session.flush()
    return {"usuario": usuario.id, "caja": caja.id}


def ingreso(ids: dict[str, int], **datos: Any) -> Ingreso:
    """Guarda un ingreso (por defecto, $5000 de cambio en efectivo)."""
    valores = {"descripcion": "Cambio", "monto": 5000, "medio": MedioDePago.EFECTIVO} | datos
    nuevo = Ingreso(caja_id=ids["caja"], usuario_id=ids["usuario"], **valores)
    db.session.add(nuevo)
    db.session.flush()
    return nuevo


def test_se_guarda_y_la_caja_tiene_sus_ingresos_en_orden(ids: dict[str, int]) -> None:
    primero = ingreso(ids)
    segundo = ingreso(ids, descripcion="Lo puso Juan", monto=2000, medio=MedioDePago.TRANSFERENCIA)

    caja = db.session.get(Caja, ids["caja"])
    assert caja is not None
    db.session.refresh(caja)
    assert caja.ingresos == [primero, segundo]
    assert primero.creado_en is not None
    assert not primero.anulado


def test_anulado_completo(ids: dict[str, int]) -> None:
    anulado = ingreso(ids, anulado_en=AHORA, anulado_por_id=ids["usuario"])

    assert anulado.anulado


@pytest.mark.parametrize(
    "datos",
    [
        {"monto": 0},
        {"monto": -500},
        {"anulado_en": AHORA},  # falta quién
        {"anulado_por_id": "usuario"},  # falta cuándo
    ],
    ids=["monto_cero", "monto_negativo", "anulado_sin_quien", "anulado_sin_cuando"],
)
def test_la_base_rechaza_lo_que_no_cierra(ids: dict[str, int], datos: dict[str, Any]) -> None:
    if datos.get("anulado_por_id") == "usuario":
        datos = {"anulado_por_id": ids["usuario"]}

    with pytest.raises(IntegrityError):
        ingreso(ids, **datos)
