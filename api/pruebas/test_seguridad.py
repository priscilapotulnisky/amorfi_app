"""Pruebas de las protecciones de base."""

import pytest
from flask import request

from amorfi import crear_app
from amorfi.seguridad import CABECERAS_DE_SEGURIDAD, TAMANO_MAXIMO_PEDIDO


def test_toda_respuesta_lleva_las_cabeceras_de_seguridad() -> None:
    cliente = crear_app("pruebas").test_client()

    for ruta in ["/api/salud", "/api/no-existe"]:  # también las respuestas de error
        respuesta = cliente.get(ruta)
        for nombre, valor in CABECERAS_DE_SEGURIDAD.items():
            assert respuesta.headers[nombre] == valor, f"{ruta}: falta {nombre}"


def test_https_obligatorio_solo_en_produccion(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SECRET_KEY", "x" * 40)
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://usuario:clave@servidor:5432/amorfi")

    en_pruebas = crear_app("pruebas").test_client().get("/api/salud")
    en_produccion = crear_app("produccion").test_client().get("/api/salud")

    assert "Strict-Transport-Security" not in en_pruebas.headers
    assert "Strict-Transport-Security" in en_produccion.headers


def test_pedido_demasiado_grande_se_rechaza_con_413() -> None:
    app = crear_app("pruebas")

    # Una ruta que lee el cuerpo del pedido, solo para esta prueba.
    @app.post("/api/recibir")
    def recibir() -> dict[str, int]:
        return {"bytes": len(request.get_data())}

    cliente = app.test_client()
    chico = cliente.post("/api/recibir", data=b"x" * 100)
    grande = cliente.post("/api/recibir", data=b"x" * (TAMANO_MAXIMO_PEDIDO + 1))

    assert chico.status_code == 200
    assert grande.status_code == 413
    assert grande.get_json()["error"]["codigo"] == "pedido_muy_grande"
