"""Pruebas de las respuestas de error."""

from typing import NoReturn

import pytest

from amorfi import crear_app


def test_ruta_inexistente_responde_404_en_json() -> None:
    cliente = crear_app("pruebas").test_client()

    respuesta = cliente.get("/api/no-existe")

    assert respuesta.status_code == 404
    assert respuesta.get_json() == {
        "error": {"codigo": "no_encontrado", "mensaje": "La ruta pedida no existe."}
    }


def test_metodo_equivocado_responde_405_en_json() -> None:
    cliente = crear_app("pruebas").test_client()

    respuesta = cliente.post("/api/salud")  # la ruta solo acepta GET

    assert respuesta.status_code == 405
    assert respuesta.get_json()["error"]["codigo"] == "metodo_no_permitido"


def test_error_inesperado_no_muestra_detalles_pero_queda_en_el_log(
    caplog: pytest.LogCaptureFixture,
) -> None:
    app = crear_app("pruebas")

    # Una ruta que falla a propósito, solo para esta prueba.
    @app.get("/api/falla")
    def fallar() -> NoReturn:
        raise RuntimeError("detalle interno secreto")

    respuesta = app.test_client().get("/api/falla")

    # El cliente recibe un mensaje genérico, sin el detalle...
    assert respuesta.status_code == 500
    assert respuesta.get_json()["error"]["codigo"] == "error_interno"
    assert "secreto" not in respuesta.get_data(as_text=True)
    # ...y el detalle queda registrado en el log.
    assert "detalle interno secreto" in caplog.text
