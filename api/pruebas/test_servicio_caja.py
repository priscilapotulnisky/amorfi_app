"""Pruebas del servicio de caja: abrir, gastos, cuánto debería haber y cerrar."""

import pytest
from sqlalchemy.exc import IntegrityError

from amorfi.extensiones import db
from amorfi.modelos import Caja, MedioDePago, Rol, Venta
from amorfi.repositorios import cajas
from amorfi.servicios.caja import (
    CajaCerrada,
    CajaNoEncontrada,
    CajaYaAbierta,
    DescripcionVacia,
    GastoNoEncontrado,
    GastoYaAnulado,
    MontoInvalido,
    NoHayCajaAbierta,
    abrir_caja,
    anular_gasto,
    caja_abierta,
    cargar_gasto,
    cerrar_caja,
    consultar_caja,
)
from amorfi.servicios.usuarios import crear_usuario

EFECTIVO = MedioDePago.EFECTIVO
TRANSFERENCIA = MedioDePago.TRANSFERENCIA


@pytest.fixture
def usuario(bd: None) -> int:
    return crear_usuario("empleado", "Empleado", "una contraseña de prueba", Rol.EMPLEADO).id


def guardar_venta(caja: Caja, usuario: int, efectivo: int, transferencia: int) -> Venta:
    """Una venta ya cobrada, guardada directo (sin ítems: acá solo importan los pagos)."""
    total = efectivo + transferencia
    venta = Venta(
        usuario_id=usuario,
        caja_id=caja.id,
        medio_de_precios=EFECTIVO,
        subtotal=total,
        total=total,
        pagado_efectivo=efectivo,
        pagado_transferencia=transferencia,
    )
    db.session.add(venta)
    db.session.commit()
    return venta


# --- Abrir ---


def test_abrir_la_caja(usuario: int) -> None:
    caja = abrir_caja(50000, 120000, usuario)

    assert caja.id is not None and caja.abierta
    assert (caja.efectivo_inicial, caja.transferencia_inicial) == (50000, 120000)
    assert caja.abierta_por_id == usuario
    assert caja_abierta().id == caja.id


def test_se_puede_abrir_en_cero(usuario: int) -> None:
    assert abrir_caja(0, 0, usuario).abierta


def test_no_se_abren_dos_cajas(usuario: int) -> None:
    abrir_caja(50000, 0, usuario)

    with pytest.raises(CajaYaAbierta):
        abrir_caja(10000, 0, usuario)


def test_si_dos_abren_a_la_vez_la_base_deja_pasar_una(
    usuario: int, monkeypatch: pytest.MonkeyPatch
) -> None:
    abrir_caja(50000, 0, usuario)
    # Como si la segunda apertura no hubiera visto la primera (llegaron al mismo tiempo).
    monkeypatch.setattr(cajas, "buscar_abierta", lambda bloquear=False: None)

    with pytest.raises(CajaYaAbierta):
        abrir_caja(10000, 0, usuario)


def test_la_base_no_permite_dos_cajas_abiertas(usuario: int) -> None:
    db.session.add_all(
        [
            Caja(abierta_por_id=usuario, efectivo_inicial=0, transferencia_inicial=0),
            Caja(abierta_por_id=usuario, efectivo_inicial=0, transferencia_inicial=0),
        ]
    )
    with pytest.raises(IntegrityError):
        db.session.flush()


@pytest.mark.parametrize(("efectivo", "transferencia"), [(-1, 0), (0, -500)])
def test_montos_iniciales_negativos(usuario: int, efectivo: int, transferencia: int) -> None:
    with pytest.raises(MontoInvalido):
        abrir_caja(efectivo, transferencia, usuario)


def test_sin_caja_abierta(usuario: int) -> None:
    with pytest.raises(NoHayCajaAbierta):
        caja_abierta()


# --- Cuánto debería haber ---


def test_lo_que_deberia_haber(usuario: int) -> None:
    caja = abrir_caja(50000, 120000, usuario)
    guardar_venta(caja, usuario, efectivo=20000, transferencia=0)
    guardar_venta(caja, usuario, efectivo=5000, transferencia=15000)  # pago dividido
    cargar_gasto("Hielo", 3000, EFECTIVO, usuario)
    cargar_gasto("Proveedor de queso", 40000, TRANSFERENCIA, usuario)

    resumen = consultar_caja(caja.id)

    assert resumen.cantidad_de_ventas == 2
    assert (resumen.ventas_efectivo, resumen.ventas_transferencia) == (25000, 15000)
    assert resumen.total_vendido == 40000
    assert (resumen.gastos_efectivo, resumen.gastos_transferencia) == (3000, 40000)
    assert resumen.efectivo_esperado == 50000 + 25000 - 3000
    assert resumen.transferencia_esperada == 120000 + 15000 - 40000


def test_las_ventas_y_los_gastos_anulados_no_cuentan(usuario: int) -> None:
    caja = abrir_caja(10000, 0, usuario)
    venta = guardar_venta(caja, usuario, efectivo=8000, transferencia=0)
    venta.anulada_en, venta.anulada_por_id = venta.creada_en, usuario
    db.session.commit()
    gasto = cargar_gasto("Hielo", 3000, EFECTIVO, usuario)
    anular_gasto(gasto.id, usuario)

    resumen = consultar_caja(caja.id)

    assert resumen.cantidad_de_ventas == 0
    assert resumen.efectivo_esperado == 10000


def test_una_caja_sin_movimientos(usuario: int) -> None:
    caja = abrir_caja(10000, 2000, usuario)

    resumen = consultar_caja(caja.id)

    assert (resumen.cantidad_de_ventas, resumen.total_vendido) == (0, 0)
    assert (resumen.efectivo_esperado, resumen.transferencia_esperada) == (10000, 2000)


def test_una_caja_que_no_existe(usuario: int) -> None:
    with pytest.raises(CajaNoEncontrada):
        consultar_caja(99999)


# --- Gastos ---


def test_cargar_un_gasto(usuario: int) -> None:
    caja = abrir_caja(10000, 0, usuario)

    gasto = cargar_gasto("  Hielo  ", 3000, EFECTIVO, usuario)

    assert (gasto.caja_id, gasto.descripcion, gasto.monto) == (caja.id, "Hielo", 3000)
    assert gasto.medio is EFECTIVO and gasto.usuario_id == usuario
    assert not gasto.anulado


def test_sin_caja_abierta_no_hay_gastos(usuario: int) -> None:
    with pytest.raises(NoHayCajaAbierta):
        cargar_gasto("Hielo", 3000, EFECTIVO, usuario)


@pytest.mark.parametrize("monto", [0, -100])
def test_montos_de_gasto_invalidos(usuario: int, monto: int) -> None:
    abrir_caja(10000, 0, usuario)

    with pytest.raises(MontoInvalido):
        cargar_gasto("Hielo", monto, EFECTIVO, usuario)


def test_un_gasto_sin_descripcion(usuario: int) -> None:
    abrir_caja(10000, 0, usuario)

    with pytest.raises(DescripcionVacia):
        cargar_gasto("   ", 3000, EFECTIVO, usuario)


def test_anular_un_gasto(usuario: int) -> None:
    abrir_caja(10000, 0, usuario)
    gasto = cargar_gasto("Hielo", 3000, EFECTIVO, usuario)

    anulado = anular_gasto(gasto.id, usuario)

    assert anulado.anulado and anulado.anulado_por_id == usuario


def test_un_gasto_no_se_anula_dos_veces(usuario: int) -> None:
    abrir_caja(10000, 0, usuario)
    gasto = cargar_gasto("Hielo", 3000, EFECTIVO, usuario)
    anular_gasto(gasto.id, usuario)

    with pytest.raises(GastoYaAnulado):
        anular_gasto(gasto.id, usuario)


def test_un_gasto_que_no_existe(usuario: int) -> None:
    with pytest.raises(GastoNoEncontrado):
        anular_gasto(99999, usuario)


def test_los_gastos_de_una_caja_cerrada_no_se_anulan(usuario: int) -> None:
    abrir_caja(10000, 0, usuario)
    gasto = cargar_gasto("Hielo", 3000, EFECTIVO, usuario)
    cerrar_caja(usuario)
    abrir_caja(7000, 0, usuario)  # aunque haya otra abierta

    with pytest.raises(CajaCerrada):
        anular_gasto(gasto.id, usuario)


# --- Cerrar ---


def test_cerrar_guarda_la_foto_de_los_numeros(usuario: int) -> None:
    caja = abrir_caja(50000, 120000, usuario)
    guardar_venta(caja, usuario, efectivo=20000, transferencia=10000)
    cargar_gasto("Hielo", 3000, EFECTIVO, usuario)

    resumen = cerrar_caja(usuario)

    assert not caja.abierta and caja.cerrada_por_id == usuario
    assert (caja.efectivo_esperado, caja.transferencia_esperada) == (67000, 130000)
    assert resumen.efectivo_esperado == 67000


def test_despues_de_cerrar_se_puede_abrir_otra(usuario: int) -> None:
    primera = abrir_caja(10000, 0, usuario)
    cerrar_caja(usuario)

    segunda = abrir_caja(67000, 130000, usuario)

    assert segunda.id != primera.id
    assert caja_abierta().id == segunda.id


def test_no_se_cierra_sin_caja_abierta(usuario: int) -> None:
    with pytest.raises(NoHayCajaAbierta):
        cerrar_caja(usuario)
