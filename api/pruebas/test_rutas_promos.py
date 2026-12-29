"""Pruebas de las rutas de promos: listarlas, crearlas y cambiar sus precios o su estado."""

from typing import Any

import pytest
from ayudantes import CONTRASENA, entrar_como, enviar
from flask.testing import FlaskClient
from werkzeug.test import TestResponse

from amorfi.datos_iniciales import leer_carta, leer_promos
from amorfi.modelos import Categoria, Rol
from amorfi.repositorios import productos, promos
from amorfi.servicios.caja import abrir_caja
from amorfi.servicios.catalogo_de_promos import cargar_promos
from amorfi.servicios.productos import cargar_carta
from amorfi.servicios.usuarios import crear_usuario


@pytest.fixture
def carta(bd: None) -> None:
    """La carta y las promos reales, un administrador y un empleado."""
    cargar_carta(leer_carta())
    cargar_promos(leer_promos())
    crear_usuario("admin", "Admin", CONTRASENA, Rol.ADMINISTRADOR)
    empleado = crear_usuario("empleado", "Empleado", CONTRASENA, Rol.EMPLEADO)
    abrir_caja(0, 0, empleado.id)


@pytest.fixture
def admin(cliente: FlaskClient, carta: None) -> FlaskClient:
    entrar_como(cliente, "admin")
    return cliente


@pytest.fixture
def empleado(cliente: FlaskClient, carta: None) -> FlaskClient:
    entrar_como(cliente, "empleado")
    return cliente


def id_de_promo(nombre: str) -> int:
    promo = promos.buscar_por_nombre(nombre)
    assert promo is not None
    return promo.id


def cambiar(cliente: FlaskClient, nombre: str, datos: Any) -> TestResponse:
    return enviar(cliente, "PATCH", f"/api/promos/{id_de_promo(nombre)}", datos)


def nombres(respuesta: TestResponse) -> list[str]:
    return [promo["nombre"] for promo in respuesta.get_json()]


# --- Listar ---


def test_el_admin_ve_todas_las_promos(admin: FlaskClient) -> None:
    respuesta = admin.get("/api/promos")

    assert respuesta.status_code == 200
    assert len(respuesta.get_json()) == 9  # Promo 1 a 8 y la Docena


def test_cada_promo_dice_que_lleva(admin: FlaskClient) -> None:
    promo_8 = next(p for p in admin.get("/api/promos").get_json() if p["nombre"] == "Promo 8")

    assert promo_8["descripcion"] == (
        "1 x Muzzarella + 1 x Especial + 12 x empanadas comunes (cualquier gusto)"
    )
    assert promo_8["componentes"][2] == {
        "producto_id": None,
        "categoria": "empanada_comun",
        "cantidad": 12,
    }


def test_la_docena_no_tiene_precio_por_transferencia(admin: FlaskClient) -> None:
    docena = next(p for p in admin.get("/api/promos").get_json() if p["nombre"] == "Docena")

    assert docena["precio_transferencia"] is None


def test_el_empleado_ve_solo_las_activas(admin: FlaskClient) -> None:
    cambiar(admin, "Promo 3", {"activo": False})
    enviar(admin, "DELETE", "/api/sesion")
    entrar_como(admin, "empleado")

    respuesta = admin.get("/api/promos")

    assert respuesta.status_code == 200
    assert "Promo 3" not in nombres(respuesta)
    assert len(respuesta.get_json()) == 8


def test_sin_sesion_no_se_ven_las_promos(cliente: FlaskClient, carta: None) -> None:
    assert cliente.get("/api/promos").status_code == 401


# --- Crear ---


def id_de_producto(nombre: str, categoria: Categoria = Categoria.PIZZA) -> int:
    producto = productos.buscar_por_nombre(categoria, nombre)
    assert producto is not None
    return producto.id


def promo_nueva(**cambios: Any) -> dict[str, Any]:
    """2 Fugazzeta + 6 empanadas especiales (ninguna promo de la carta las lleva)."""
    return {
        "nombre": "Promo del finde",
        "precio_efectivo": 20000,
        "precio_transferencia": 21000,
        "componentes": [
            {"producto_id": id_de_producto("Fugazzeta"), "cantidad": 2},
            {"categoria": "empanada_especial", "cantidad": 6},
        ],
        **cambios,
    }


def crear(cliente: FlaskClient, datos: Any) -> TestResponse:
    return enviar(cliente, "POST", "/api/promos", datos)


def test_el_admin_crea_una_promo(admin: FlaskClient) -> None:
    respuesta = crear(admin, promo_nueva(nombre="  Promo del finde "))

    assert respuesta.status_code == 201
    datos = respuesta.get_json()
    assert datos["nombre"] == "Promo del finde"
    assert datos["descripcion"] == "2 x Fugazzeta + 6 x empanadas especiales"
    assert (datos["precio_efectivo"], datos["precio_transferencia"]) == (20000, 21000)
    assert datos["activo"] is True
    assert nombres(admin.get("/api/promos"))[-1] == "Promo del finde"


def test_una_promo_creada_se_detecta_sola_al_vender(admin: FlaskClient) -> None:
    crear(admin, promo_nueva())
    bondiola = id_de_producto("Bondiola", Categoria.EMPANADA_ESPECIAL)
    atun = id_de_producto("Atún", Categoria.EMPANADA_ESPECIAL)
    fugazzeta = id_de_producto("Fugazzeta")

    respuesta = enviar(
        admin,
        "POST",
        "/api/ventas",
        {
            "medio_de_precios": "efectivo",
            "items": [
                {"tipo": "producto", "producto_id": fugazzeta, "cantidad": 2, "forma": "molde"},
                {"tipo": "producto", "producto_id": bondiola, "cantidad": 4},
                {"tipo": "producto", "producto_id": atun, "cantidad": 2},
            ],
            "pagado_efectivo": 20000,
            "pagado_transferencia": 0,
        },
    )

    assert respuesta.status_code == 201
    assert respuesta.get_json()["total"] == 20000
    assert [p["nombre"] for p in respuesta.get_json()["promos_aplicadas"]] == ["Promo del finde"]


def test_crear_una_promo_solo_en_efectivo(admin: FlaskClient) -> None:
    respuesta = crear(admin, promo_nueva(precio_transferencia=None))

    assert respuesta.status_code == 201
    assert respuesta.get_json()["precio_transferencia"] is None


def test_lo_repetido_se_suma(admin: FlaskClient) -> None:
    postres = {"categoria": "postre", "cantidad": 2}

    respuesta = crear(admin, promo_nueva(componentes=[postres, postres]))

    assert respuesta.get_json()["descripcion"] == "4 x postres"


def test_no_se_repite_el_nombre_de_una_promo(admin: FlaskClient) -> None:
    respuesta = crear(admin, promo_nueva(nombre="PROMO 1"))

    assert respuesta.status_code == 409
    assert respuesta.get_json()["error"]["codigo"] == "promo_repetida"


def test_lo_que_no_puede_llevar_una_promo(admin: FlaskClient) -> None:
    fuga = id_de_producto("Fugazzeta")
    desactivada = id_de_producto("Calabresa")
    enviar(admin, "PATCH", f"/api/productos/{desactivada}", {"activo": False})
    invalidos: list[dict[str, Any]] = [
        {"categoria": "pizza", "cantidad": 2},  # las pizzas, de a una
        {"categoria": "otro", "cantidad": 2},
        {"producto_id": id_de_producto("Carne", Categoria.EMPANADA_COMUN), "cantidad": 2},
        {"producto_id": 999_999, "cantidad": 2},
        {"producto_id": desactivada, "cantidad": 2},
        {"producto_id": fuga, "cantidad": 1},  # una sola cosa no es una promo
    ]

    for componente in invalidos:
        respuesta = crear(admin, promo_nueva(componentes=[componente]))
        assert respuesta.status_code == 409, componente
        assert respuesta.get_json()["error"]["codigo"] == "componente_invalido"

    assert len(promos.listar()) == 9  # no se guardó ninguna


@pytest.mark.parametrize(
    "cambios",
    [
        {"nombre": "  "},
        {"precio_efectivo": 0},
        {"precio_efectivo": None},
        {"componentes": []},
        {"componentes": [{"cantidad": 2}]},  # ni producto ni categoría
        {"componentes": [{"producto_id": 1, "categoria": "postre", "cantidad": 2}]},
        {"componentes": [{"categoria": "postre", "cantidad": 0}]},
        {"activo": False},  # dato de más
    ],
)
def test_crear_con_datos_invalidos_da_400(admin: FlaskClient, cambios: Any) -> None:
    assert crear(admin, promo_nueva(**cambios)).status_code == 400


def test_para_crear_hay_que_mandar_el_precio_por_transferencia(admin: FlaskClient) -> None:
    datos = promo_nueva()
    del datos["precio_transferencia"]

    assert crear(admin, datos).status_code == 400


def test_el_empleado_no_puede_crear_promos(empleado: FlaskClient) -> None:
    assert crear(empleado, promo_nueva()).status_code == 403


# --- Cambiar ---


def test_el_admin_cambia_los_precios(admin: FlaskClient) -> None:
    respuesta = cambiar(admin, "Promo 1", {"precio_efectivo": 23000, "precio_transferencia": 24000})

    assert respuesta.status_code == 200
    datos = respuesta.get_json()
    assert (datos["precio_efectivo"], datos["precio_transferencia"]) == (23000, 24000)
    assert datos["activo"] is True  # lo que no se manda no cambia


def test_transferencia_null_deja_la_promo_solo_en_efectivo(admin: FlaskClient) -> None:
    respuesta = cambiar(admin, "Promo 1", {"precio_transferencia": None})

    assert respuesta.status_code == 200
    assert respuesta.get_json()["precio_transferencia"] is None
    assert respuesta.get_json()["precio_efectivo"] == 22500


def test_una_promo_desactivada_no_se_aplica_en_las_ventas(admin: FlaskClient) -> None:
    # Promo 1: 2 Muzzarella + 1 Especial. Desactivada, se cobran sueltas.
    cambiar(admin, "Promo 1", {"activo": False})
    muzza = productos.buscar_por_nombre(Categoria.PIZZA, "Muzzarella")
    especial = productos.buscar_por_nombre(Categoria.PIZZA, "Especial")
    assert muzza is not None and especial is not None
    sueltas = 2 * muzza.precio_efectivo + especial.precio_efectivo

    respuesta = enviar(
        admin,
        "POST",
        "/api/ventas",
        {
            "medio_de_precios": "efectivo",
            "items": [
                {"tipo": "producto", "producto_id": muzza.id, "cantidad": 2, "forma": "piedra"},
                {"tipo": "producto", "producto_id": especial.id, "forma": "piedra"},
            ],
            "pagado_efectivo": sueltas,
            "pagado_transferencia": 0,
        },
    )

    assert respuesta.status_code == 201
    assert respuesta.get_json()["promos_aplicadas"] == []
    assert respuesta.get_json()["total"] == sueltas


def test_una_promo_que_no_existe_da_404(admin: FlaskClient) -> None:
    respuesta = enviar(admin, "PATCH", "/api/promos/99999", {"activo": False})

    assert respuesta.status_code == 404
    assert respuesta.get_json()["error"]["codigo"] == "promo_no_encontrada"


@pytest.mark.parametrize(
    "datos",
    [
        {},  # ningún cambio
        {"precio_efectivo": None},  # solo transferencia puede ir en null
        {"activo": None},
        {"precio_efectivo": 0},
        {"precio_transferencia": -100},
        {"precio_efectivo": "23000"},  # texto en vez de número
        {"nombre": "Otra"},  # el nombre no se cambia
        {"componentes": []},  # lo que lleva tampoco
    ],
)
def test_datos_invalidos_dan_400(admin: FlaskClient, datos: Any) -> None:
    respuesta = cambiar(admin, "Promo 1", datos)

    assert respuesta.status_code == 400
    promo_1 = promos.buscar_por_nombre("Promo 1")
    assert promo_1 is not None
    assert promo_1.precio_efectivo == 22500  # no cambió nada


def test_el_empleado_no_puede_cambiar_promos(empleado: FlaskClient) -> None:
    respuesta = cambiar(empleado, "Promo 1", {"activo": False})

    assert respuesta.status_code == 403


def test_sin_codigo_csrf_no_se_cambia(admin: FlaskClient) -> None:
    respuesta = admin.patch(f"/api/promos/{id_de_promo('Promo 1')}", json={"activo": False})

    assert respuesta.status_code == 403
    assert respuesta.get_json()["error"]["codigo"] == "csrf_invalido"
