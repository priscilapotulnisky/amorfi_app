"""Pruebas de las salidas de stock: lo que sale sin venderse (regalos, consumo del personal)."""

from datetime import timedelta
from typing import Any

import pytest
from ayudantes import CONTRASENA, entrar_como, enviar
from flask.testing import FlaskClient
from werkzeug.test import TestResponse

from amorfi.extensiones import db
from amorfi.modelos import Categoria, Rol, SalidaDeStock
from amorfi.repositorios import movimientos_de_stock
from amorfi.servicios.productos import DatosDeProducto, crear_producto, modificar_producto
from amorfi.servicios.usuarios import crear_usuario


@pytest.fixture
def ids(bd: None) -> dict[str, int]:
    """Usuarios y productos con y sin stock (uno desactivado); devuelve los ids."""
    crear_usuario("admin", "Admin", CONTRASENA, Rol.ADMINISTRADOR)
    crear_usuario("empleado", "Ana", CONTRASENA, Rol.EMPLEADO)

    def crear(nombre: str, categoria: Categoria, precio: int = 2200) -> int:
        return crear_producto(DatosDeProducto(nombre, categoria, precio, precio)).id

    ids = {
        "carne": crear("Carne", Categoria.EMPANADA_COMUN),
        "flan": crear("Flan", Categoria.POSTRE, 6000),
        "muzza": crear("Muzzarella", Categoria.PIZZA, 8000),
        "vieja": crear("Vieja", Categoria.EMPANADA_COMUN),
    }
    modificar_producto(ids["vieja"], activo=False)
    return ids


@pytest.fixture
def empleado(cliente: FlaskClient, ids: dict[str, int]) -> FlaskClient:
    """Sesión de empleado, con 10 de carne y 4 flanes en stock."""
    entrar_como(cliente, "empleado")
    enviar(
        cliente,
        "POST",
        "/api/produccion",
        {
            "items": [
                {"producto_id": ids["carne"], "cantidad": 10},
                {"producto_id": ids["flan"], "cantidad": 4},
            ]
        },
    )
    return cliente


def cargar(cliente: FlaskClient, items: Any, motivo: str = "regalo", **datos: Any) -> TestResponse:
    return enviar(cliente, "POST", "/api/salidas", {"items": items, "motivo": motivo} | datos)


def stock(cliente: FlaskClient) -> dict[str, int]:
    return {s["nombre"]: s["cantidad"] for s in cliente.get("/api/stock").get_json()}


# --- Cargar ---


def test_un_regalo_resta_del_stock(empleado: FlaskClient, ids: dict[str, int]) -> None:
    respuesta = cargar(
        empleado, [{"producto_id": ids["carne"], "cantidad": 2}], nota="  A Juan, por la demora "
    )

    assert respuesta.status_code == 201
    salida = respuesta.get_json()
    assert salida["motivo"] == "regalo"
    assert salida["nota"] == "A Juan, por la demora"
    assert salida["usuario"] == "Ana"
    assert salida["items"] == [
        {
            "producto_id": ids["carne"],
            "nombre": "Carne",
            "categoria": "empanada_comun",
            "cantidad": 2,
        }
    ]
    assert salida["anulado"] is False
    assert stock(empleado) == {"Carne": 8, "Flan": 4}


def test_consumo_del_personal_sin_nota_y_con_producto_repetido(
    empleado: FlaskClient, ids: dict[str, int]
) -> None:
    respuesta = cargar(
        empleado,
        [
            {"producto_id": ids["carne"], "cantidad": 1},
            {"producto_id": ids["flan"], "cantidad": 1},
            {"producto_id": ids["carne"], "cantidad": 2},
        ],
        motivo="consumo_personal",
        nota="   ",
    )

    salida = respuesta.get_json()
    assert salida["motivo"] == "consumo_personal"
    assert salida["nota"] is None  # una nota de solo espacios no se guarda
    # El repetido se suma en un solo renglón.
    assert [(i["nombre"], i["cantidad"]) for i in salida["items"]] == [("Carne", 3), ("Flan", 1)]
    assert stock(empleado) == {"Carne": 7, "Flan": 3}


def test_sin_stock_lo_que_falta_se_anota_como_produccion(
    empleado: FlaskClient, ids: dict[str, int]
) -> None:
    # Hay 4 flanes y se regalan 6: los 2 que faltan se armaron en el momento.
    respuesta = cargar(empleado, [{"producto_id": ids["flan"], "cantidad": 6}])

    assert respuesta.status_code == 201
    assert stock(empleado)["Flan"] == 0  # nunca negativo


@pytest.mark.parametrize(
    ("producto", "codigo"),
    [
        ("muzza", "producto_sin_stock"),
        ("vieja", "producto_desactivado"),
    ],
)
def test_productos_que_no_pueden_salir(
    empleado: FlaskClient, ids: dict[str, int], producto: str, codigo: str
) -> None:
    respuesta = cargar(
        empleado,
        [
            {"producto_id": ids["carne"], "cantidad": 2},
            {"producto_id": ids[producto], "cantidad": 1},
        ],
    )

    assert respuesta.status_code == 400
    assert respuesta.get_json()["error"]["codigo"] == codigo
    assert stock(empleado) == {"Carne": 10, "Flan": 4}  # la carne tampoco salió
    assert empleado.get("/api/salidas").get_json() == []


def test_un_producto_que_no_existe(empleado: FlaskClient) -> None:
    respuesta = cargar(empleado, [{"producto_id": 99999, "cantidad": 2}])

    assert respuesta.status_code == 400
    assert respuesta.get_json()["error"]["codigo"] == "producto_no_encontrado"


@pytest.mark.parametrize(
    "datos",
    [
        {"items": [], "motivo": "regalo"},
        {"items": [{"producto_id": 1, "cantidad": 0}], "motivo": "regalo"},
        {"items": [{"producto_id": 1, "cantidad": 2}], "motivo": "se_cayo"},  # motivo desconocido
        {"items": [{"producto_id": 1, "cantidad": 2}]},  # falta el motivo
        {"items": [{"producto_id": 1, "cantidad": 2}], "motivo": "regalo", "nota": "x" * 201},
        {"items": [{"producto_id": 1, "cantidad": 2}], "motivo": "regalo", "precio": 0},
    ],
    ids=["vacia", "cantidad_cero", "motivo_desconocido", "sin_motivo", "nota_larga", "de_mas"],
)
def test_datos_invalidos_dan_400(empleado: FlaskClient, datos: dict[str, Any]) -> None:
    respuesta = enviar(empleado, "POST", "/api/salidas", datos)

    assert respuesta.status_code == 400
    assert respuesta.get_json()["error"]["codigo"] == "pedido_invalido"


# --- Listar ---


def test_lista_las_de_hoy_con_las_anuladas(empleado: FlaskClient, ids: dict[str, int]) -> None:
    primera = cargar(empleado, [{"producto_id": ids["carne"], "cantidad": 1}]).get_json()
    segunda = cargar(empleado, [{"producto_id": ids["flan"], "cantidad": 1}]).get_json()
    enviar(empleado, "POST", f"/api/salidas/{primera['id']}/anular")
    # Una de ayer no aparece.
    vieja = cargar(empleado, [{"producto_id": ids["carne"], "cantidad": 1}]).get_json()
    de_ayer = db.session.get(SalidaDeStock, vieja["id"])
    assert de_ayer is not None
    de_ayer.creado_en -= timedelta(days=1)
    db.session.commit()

    respuesta = empleado.get("/api/salidas")

    assert respuesta.status_code == 200
    assert [(s["id"], s["anulado"]) for s in respuesta.get_json()] == [
        (primera["id"], True),
        (segunda["id"], False),
    ]


# --- Anular ---


def test_anular_devuelve_al_stock(empleado: FlaskClient, ids: dict[str, int]) -> None:
    salida = cargar(empleado, [{"producto_id": ids["carne"], "cantidad": 3}]).get_json()

    respuesta = enviar(empleado, "POST", f"/api/salidas/{salida['id']}/anular")

    assert respuesta.status_code == 200
    anulada = respuesta.get_json()
    assert anulada["anulado"] is True
    assert anulada["anulado_en"] is not None
    assert anulada["items"] == salida["items"]  # sigue diciendo qué había salido
    assert stock(empleado)["Carne"] == 10


def test_anular_deja_lo_que_se_armo_en_el_momento(
    empleado: FlaskClient, ids: dict[str, int]
) -> None:
    # Hay 4 flanes, salen 6 (se arman 2) y se anula: vuelven los 6, y quedan 6.
    salida = cargar(empleado, [{"producto_id": ids["flan"], "cantidad": 6}]).get_json()

    enviar(empleado, "POST", f"/api/salidas/{salida['id']}/anular")

    assert stock(empleado)["Flan"] == 6


def test_no_se_anula_dos_veces(empleado: FlaskClient, ids: dict[str, int]) -> None:
    salida = cargar(empleado, [{"producto_id": ids["carne"], "cantidad": 3}]).get_json()
    enviar(empleado, "POST", f"/api/salidas/{salida['id']}/anular")

    respuesta = enviar(empleado, "POST", f"/api/salidas/{salida['id']}/anular")

    assert respuesta.status_code == 409
    assert respuesta.get_json()["error"]["codigo"] == "salida_ya_anulada"
    assert stock(empleado)["Carne"] == 10  # no devolvió de más


def test_anular_una_que_no_existe(empleado: FlaskClient) -> None:
    respuesta = enviar(empleado, "POST", "/api/salidas/99999/anular")

    assert respuesta.status_code == 404
    assert respuesta.get_json()["error"]["codigo"] == "salida_no_encontrada"


# --- Permisos ---


def test_el_admin_tambien_carga_y_anula(cliente: FlaskClient, ids: dict[str, int]) -> None:
    entrar_como(cliente, "admin")

    salida = cargar(cliente, [{"producto_id": ids["carne"], "cantidad": 1}])
    anulada = enviar(cliente, "POST", f"/api/salidas/{salida.get_json()['id']}/anular")

    assert salida.status_code == 201
    assert anulada.status_code == 200
    assert cliente.get("/api/salidas").status_code == 200


def test_sin_sesion_no_se_puede_nada(cliente: FlaskClient, ids: dict[str, int]) -> None:
    assert cliente.get("/api/salidas").status_code == 401
    assert cargar(cliente, [{"producto_id": ids["carne"], "cantidad": 1}]).status_code == 401
    assert enviar(cliente, "POST", "/api/salidas/1/anular").status_code == 401


def test_sin_codigo_csrf_no_se_carga(empleado: FlaskClient, ids: dict[str, int]) -> None:
    respuesta = empleado.post(
        "/api/salidas",
        json={"items": [{"producto_id": ids["carne"], "cantidad": 1}], "motivo": "regalo"},
    )

    assert respuesta.status_code == 403
    assert movimientos_de_stock.stock_por_producto()[ids["carne"]] == 10
