"""Pruebas de los ingresos de la caja: plata que entra sin ser una venta (ej.: cambio)."""

from typing import Any

import pytest
from ayudantes import CONTRASENA, entrar_como, enviar
from flask.testing import FlaskClient
from werkzeug.test import TestResponse

from amorfi.extensiones import db
from amorfi.modelos import Caja, MedioDePago, MedioDePrecios, Rol, Venta
from amorfi.servicios.caja import (
    CajaCerrada,
    DescripcionVacia,
    IngresoNoEncontrado,
    IngresoYaAnulado,
    MontoInvalido,
    NoHayCajaAbierta,
    abrir_caja,
    anular_ingreso,
    cargar_gasto,
    cargar_ingreso,
    cerrar_caja,
    consultar_caja,
)
from amorfi.servicios.usuarios import crear_usuario

EFECTIVO = MedioDePago.EFECTIVO
TRANSFERENCIA = MedioDePago.TRANSFERENCIA


@pytest.fixture
def usuario(bd: None) -> int:
    return crear_usuario("empleado", "Empleado", CONTRASENA, Rol.EMPLEADO).id


def guardar_venta(caja: Caja, usuario: int, efectivo: int) -> None:
    """Una venta ya cobrada en efectivo, guardada directo (acá solo importa el pago)."""
    db.session.add(
        Venta(
            usuario_id=usuario,
            caja_id=caja.id,
            medio_de_precios=MedioDePrecios.EFECTIVO,
            subtotal=efectivo,
            total=efectivo,
            pagado_efectivo=efectivo,
            pagado_transferencia=0,
        )
    )
    db.session.commit()


# --- El servicio ---


def test_cargar_un_ingreso(usuario: int) -> None:
    caja = abrir_caja(10000, 0, usuario)

    ingreso = cargar_ingreso("  Cambio que trajo Juan ", 5000, EFECTIVO, usuario)

    assert ingreso.id is not None and ingreso.caja_id == caja.id
    assert (ingreso.descripcion, ingreso.monto, ingreso.medio) == (
        "Cambio que trajo Juan",
        5000,
        EFECTIVO,
    )
    assert ingreso.usuario_id == usuario and not ingreso.anulado


def test_los_ingresos_suman_en_lo_que_deberia_haber_pero_no_son_ventas(usuario: int) -> None:
    caja = abrir_caja(10000, 20000, usuario)
    guardar_venta(caja, usuario, 8000)
    cargar_ingreso("Cambio", 5000, EFECTIVO, usuario)
    cargar_ingreso("Lo pasó Ana", 3000, TRANSFERENCIA, usuario)
    cargar_gasto("Hielo", 1000, EFECTIVO, usuario)

    resumen = consultar_caja(caja.id)

    assert (resumen.ingresos_efectivo, resumen.ingresos_transferencia) == (5000, 3000)
    assert resumen.efectivo_esperado == 10000 + 8000 + 5000 - 1000
    assert resumen.transferencia_esperada == 20000 + 3000
    assert resumen.total_vendido == 8000  # los ingresos no son ventas
    assert resumen.cantidad_de_ventas == 1


def test_un_ingreso_anulado_no_suma(usuario: int) -> None:
    caja = abrir_caja(10000, 0, usuario)
    ingreso = cargar_ingreso("Cambio", 5000, EFECTIVO, usuario)

    anulado = anular_ingreso(ingreso.id, usuario)

    assert anulado.anulado and anulado.anulado_por_id == usuario
    resumen = consultar_caja(caja.id)
    assert (resumen.ingresos_efectivo, resumen.efectivo_esperado) == (0, 10000)
    with pytest.raises(IngresoYaAnulado):
        anular_ingreso(ingreso.id, usuario)


def test_el_cierre_guarda_la_foto_con_los_ingresos(usuario: int) -> None:
    abrir_caja(10000, 0, usuario)
    cargar_ingreso("Cambio", 5000, EFECTIVO, usuario)

    resumen = cerrar_caja(usuario)

    assert resumen.caja.efectivo_esperado == 15000


def test_sin_caja_abierta_no_hay_ingresos(usuario: int) -> None:
    with pytest.raises(NoHayCajaAbierta):
        cargar_ingreso("Cambio", 5000, EFECTIVO, usuario)


@pytest.mark.parametrize(
    ("descripcion", "monto", "error"),
    [("   ", 5000, DescripcionVacia), ("Cambio", 0, MontoInvalido), ("Cambio", -1, MontoInvalido)],
    ids=["sin_descripcion", "monto_cero", "monto_negativo"],
)
def test_ingresos_invalidos(usuario: int, descripcion: str, monto: int, error: type) -> None:
    abrir_caja(10000, 0, usuario)

    with pytest.raises(error, match="ingreso"):
        cargar_ingreso(descripcion, monto, EFECTIVO, usuario)


def test_un_ingreso_que_no_existe(usuario: int) -> None:
    with pytest.raises(IngresoNoEncontrado):
        anular_ingreso(999_999, usuario)


def test_los_ingresos_de_una_caja_cerrada_no_se_anulan(usuario: int) -> None:
    abrir_caja(10000, 0, usuario)
    ingreso = cargar_ingreso("Cambio", 5000, EFECTIVO, usuario)
    cerrar_caja(usuario)

    with pytest.raises(CajaCerrada):
        anular_ingreso(ingreso.id, usuario)


# --- Las rutas ---


@pytest.fixture
def empleado(cliente: FlaskClient, usuario: int) -> FlaskClient:
    entrar_como(cliente, "empleado")
    return cliente


def ingreso(cliente: FlaskClient, **cambios: Any) -> TestResponse:
    datos = {"descripcion": "Cambio", "monto": 5000, "medio": "efectivo", **cambios}
    return enviar(cliente, "POST", "/api/ingresos", datos)


def abrir(cliente: FlaskClient) -> None:
    datos = {"efectivo_inicial": 10000, "transferencia_inicial": 0}
    assert enviar(cliente, "POST", "/api/caja", datos).status_code == 201


def test_cargar_y_anular_por_las_rutas(empleado: FlaskClient) -> None:
    abrir(empleado)

    cargado = ingreso(empleado)
    assert cargado.status_code == 201
    datos = cargado.get_json()
    assert (datos["descripcion"], datos["monto"], datos["medio"]) == ("Cambio", 5000, "efectivo")

    caja = empleado.get("/api/caja").get_json()
    assert (caja["ingresos_efectivo"], caja["ingresos_transferencia"]) == (5000, 0)
    assert caja["efectivo_esperado"] == 15000
    assert caja["total_vendido"] == 0
    assert [i["id"] for i in caja["ingresos"]] == [datos["id"]]

    anulado = enviar(empleado, "POST", f"/api/ingresos/{datos['id']}/anular")
    assert anulado.status_code == 200
    assert anulado.get_json()["anulado"] is True
    caja = empleado.get("/api/caja").get_json()
    assert caja["efectivo_esperado"] == 10000
    assert caja["ingresos"][0]["anulado"] is True  # sigue en la lista, marcado

    otra_vez = enviar(empleado, "POST", f"/api/ingresos/{datos['id']}/anular")
    assert otra_vez.status_code == 409
    assert otra_vez.get_json()["error"]["codigo"] == "ingreso_ya_anulado"


def test_sin_caja_no_hay_ingresos_por_la_ruta(empleado: FlaskClient) -> None:
    respuesta = ingreso(empleado)

    assert respuesta.status_code == 409
    assert respuesta.get_json()["error"]["codigo"] == "no_hay_caja_abierta"


@pytest.mark.parametrize(
    "cambios",
    [{"descripcion": ""}, {"monto": 0}, {"medio": "cheque"}, {"otro": 1}],
    ids=["sin_descripcion", "monto_cero", "medio_desconocido", "campo_de_mas"],
)
def test_datos_de_ingreso_invalidos(empleado: FlaskClient, cambios: dict[str, Any]) -> None:
    abrir(empleado)

    assert ingreso(empleado, **cambios).status_code == 400


def test_un_ingreso_que_no_existe_da_404(empleado: FlaskClient) -> None:
    respuesta = enviar(empleado, "POST", "/api/ingresos/999999/anular")

    assert respuesta.status_code == 404
    assert respuesta.get_json()["error"]["codigo"] == "ingreso_no_encontrado"


def test_un_ingreso_de_una_caja_cerrada_no_se_anula_por_la_ruta(empleado: FlaskClient) -> None:
    abrir(empleado)
    id_ingreso = ingreso(empleado).get_json()["id"]
    enviar(empleado, "POST", "/api/caja/cerrar")

    respuesta = enviar(empleado, "POST", f"/api/ingresos/{id_ingreso}/anular")

    assert respuesta.status_code == 409
    assert respuesta.get_json()["error"]["codigo"] == "caja_cerrada"


def test_el_historial_de_cajas_trae_los_ingresos(empleado: FlaskClient) -> None:
    abrir(empleado)
    ingreso(empleado, monto=2000)

    (caja,) = empleado.get("/api/cajas").get_json()["resultados"]

    assert caja["ingresos_efectivo"] == 2000
    assert len(caja["ingresos"]) == 1


def test_sin_sesion_no_se_cargan_ingresos(cliente: FlaskClient, usuario: int) -> None:
    assert ingreso(cliente).status_code == 401
