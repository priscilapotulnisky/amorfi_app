"""Pruebas del historial: las ventas y las cajas anteriores."""

from datetime import UTC, datetime
from typing import Any

import pytest
from ayudantes import CONTRASENA, entrar_como, enviar
from flask.testing import FlaskClient

from amorfi.extensiones import db
from amorfi.modelos import Categoria, FormaDePizza, MedioDePago, MedioDePrecios, Rol, Venta
from amorfi.servicios.caja import abrir_caja, cargar_gasto, cerrar_caja
from amorfi.servicios.historial import FiltrosDeVentas, listar_cajas, listar_ventas
from amorfi.servicios.productos import DatosDeProducto, crear_producto
from amorfi.servicios.usuarios import crear_usuario
from amorfi.servicios.ventas import DatosDeVenta, ItemDeProducto, anular_venta, registrar_venta


@pytest.fixture
def ids(bd: None) -> dict[str, int]:
    """Usuarios y una pizza. Sin caja abierta."""
    crear_usuario("admin", "Admin", CONTRASENA, Rol.ADMINISTRADOR)
    empleado = crear_usuario("empleado", "Empleado", CONTRASENA, Rol.EMPLEADO)
    muzza = crear_producto(DatosDeProducto("Muzzarella", Categoria.PIZZA, 8000, 8500))
    return {"usuario": empleado.id, "muzza": muzza.id}


def vender(ids: dict[str, int], cantidad: int = 1, el: datetime | None = None) -> Venta:
    """Vende muzzarellas en efectivo; con "el", le pone esa fecha y hora a la venta."""
    items = [ItemDeProducto(ids["muzza"], cantidad, forma=FormaDePizza.PIEDRA)]
    venta = registrar_venta(
        DatosDeVenta(MedioDePrecios.EFECTIVO, items, 8000 * cantidad, 0), ids["usuario"]
    )
    if el is not None:
        venta.creada_en = el
        db.session.commit()
    return venta


def ids_de(ventas: Any) -> list[int]:
    return [venta.id for venta in ventas]


# --- Ventas (servicio) ---


def test_en_orden_de_llegada(ids: dict[str, int]) -> None:
    abrir_caja(0, 0, ids["usuario"])
    ventas = [vender(ids) for _ in range(3)]

    pagina = listar_ventas(FiltrosDeVentas())

    assert ids_de(pagina.elementos) == ids_de(ventas)
    assert pagina.total == 3


def test_de_a_paginas(ids: dict[str, int]) -> None:
    abrir_caja(0, 0, ids["usuario"])
    ventas = [vender(ids) for _ in range(5)]

    segunda = listar_ventas(FiltrosDeVentas(pagina=2, por_pagina=2))
    tercera = listar_ventas(FiltrosDeVentas(pagina=3, por_pagina=2))

    assert ids_de(segunda.elementos) == [ventas[2].id, ventas[3].id]
    assert ids_de(tercera.elementos) == [ventas[4].id]
    assert segunda.total == 5


def test_las_fechas_son_dias_de_argentina(ids: dict[str, int]) -> None:
    abrir_caja(0, 0, ids["usuario"])
    # 10/12 a las 22:00 en Argentina = 11/12 a la 01:00 en UTC: es del día 10.
    del_10 = vender(ids, el=datetime(2026, 12, 11, 1, 0, tzinfo=UTC))
    # 11/12 a las 00:30 en Argentina = 11/12 a las 03:30 en UTC: es del día 11.
    del_11 = vender(ids, el=datetime(2026, 12, 11, 3, 30, tzinfo=UTC))
    vender(ids, el=datetime(2026, 12, 13, 15, 0, tzinfo=UTC))

    def entre(desde: str, hasta: str) -> list[int]:
        filtros = FiltrosDeVentas(
            desde=datetime.fromisoformat(desde).date(), hasta=datetime.fromisoformat(hasta).date()
        )
        return ids_de(listar_ventas(filtros).elementos)

    assert entre("2026-12-10", "2026-12-10") == [del_10.id]
    assert entre("2026-12-11", "2026-12-11") == [del_11.id]
    assert entre("2026-12-10", "2026-12-12") == [del_10.id, del_11.id]


def test_filtrar_por_caja(ids: dict[str, int]) -> None:
    primera = abrir_caja(0, 0, ids["usuario"])
    de_la_primera = vender(ids)
    cerrar_caja(ids["usuario"])
    abrir_caja(0, 0, ids["usuario"])
    vender(ids)

    pagina = listar_ventas(FiltrosDeVentas(caja_id=primera.id))

    assert ids_de(pagina.elementos) == [de_la_primera.id]


def test_las_anuladas_se_muestran_salvo_que_se_pida(ids: dict[str, int]) -> None:
    abrir_caja(0, 0, ids["usuario"])
    vigente = vender(ids)
    anulada = vender(ids)
    anular_venta(anulada.id, ids["usuario"])

    todas = listar_ventas(FiltrosDeVentas())
    vigentes = listar_ventas(FiltrosDeVentas(incluir_anuladas=False))

    assert ids_de(todas.elementos) == [vigente.id, anulada.id]
    assert ids_de(vigentes.elementos) == [vigente.id]


# --- Cajas (servicio) ---


def test_las_cajas_con_sus_numeros(ids: dict[str, int]) -> None:
    primera = abrir_caja(10000, 0, ids["usuario"])
    vender(ids, cantidad=2)  # una venta de 2 muzzarellas
    cargar_gasto("Hielo", 3000, MedioDePago.EFECTIVO, ids["usuario"])
    cerrar_caja(ids["usuario"])
    segunda = abrir_caja(15000, 500, ids["usuario"])
    vender(ids)

    pagina = listar_cajas()

    assert [r.caja.id for r in pagina.elementos] == [segunda.id, primera.id]
    nueva, vieja = pagina.elementos
    assert (vieja.cantidad_de_ventas, vieja.efectivo_esperado) == (1, 10000 + 16000 - 3000)
    assert (nueva.cantidad_de_ventas, nueva.efectivo_esperado) == (1, 15000 + 8000)
    assert nueva.transferencia_esperada == 500


# --- Las rutas ---


def test_la_ruta_de_ventas(cliente: FlaskClient, ids: dict[str, int]) -> None:
    abrir_caja(0, 0, ids["usuario"])
    venta = vender(ids, el=datetime(2026, 12, 11, 1, 0, tzinfo=UTC))
    entrar_como(cliente, "empleado")

    respuesta = cliente.get("/api/ventas?desde=2026-12-10&hasta=2026-12-10&por_pagina=10")

    assert respuesta.status_code == 200
    datos = respuesta.get_json()
    assert (datos["total"], datos["pagina"], datos["por_pagina"]) == (1, 1, 10)
    assert datos["resultados"][0]["id"] == venta.id
    assert datos["resultados"][0]["items"][0]["nombre"] == "Muzzarella"


@pytest.mark.parametrize(
    "consulta",
    [
        "pagina=0",
        "por_pagina=101",
        "pagina=dos",
        "desde=10-12-2026",  # la fecha va como año-mes-día
        "desde=2026-12-11&hasta=2026-12-10",
        "caja_id=0",
        "orden=viejo",  # parámetro que no existe
    ],
)
def test_filtros_invalidos(cliente: FlaskClient, ids: dict[str, int], consulta: str) -> None:
    entrar_como(cliente, "empleado")

    respuesta = cliente.get(f"/api/ventas?{consulta}")

    assert respuesta.status_code == 400
    assert respuesta.get_json()["error"]["codigo"] == "pedido_invalido"


def test_la_ruta_de_cajas(cliente: FlaskClient, ids: dict[str, int]) -> None:
    abrir_caja(10000, 0, ids["usuario"])
    vender(ids)
    cerrar_caja(ids["usuario"])
    entrar_como(cliente, "empleado")
    enviar(cliente, "POST", "/api/caja", {"efectivo_inicial": 18000, "transferencia_inicial": 0})

    datos = cliente.get("/api/cajas?por_pagina=1").get_json()

    assert (datos["total"], len(datos["resultados"])) == (2, 1)
    assert datos["resultados"][0]["abierta"] is True  # la más nueva primero


def test_ver_una_caja_cerrada(cliente: FlaskClient, ids: dict[str, int]) -> None:
    caja = abrir_caja(10000, 0, ids["usuario"])
    vender(ids)
    cerrar_caja(ids["usuario"])
    entrar_como(cliente, "empleado")

    respuesta = cliente.get(f"/api/cajas/{caja.id}")

    assert respuesta.status_code == 200
    datos = respuesta.get_json()
    assert datos["abierta"] is False
    assert (datos["cantidad_de_ventas"], datos["efectivo_esperado"]) == (1, 18000)


def test_una_caja_que_no_existe(cliente: FlaskClient, ids: dict[str, int]) -> None:
    entrar_como(cliente, "empleado")

    respuesta = cliente.get("/api/cajas/99999")

    assert respuesta.status_code == 404
    assert respuesta.get_json()["error"]["codigo"] == "caja_no_encontrada"


def test_sin_sesion_no_hay_historial(cliente: FlaskClient, ids: dict[str, int]) -> None:
    assert cliente.get("/api/ventas").status_code == 401
    assert cliente.get("/api/cajas").status_code == 401
