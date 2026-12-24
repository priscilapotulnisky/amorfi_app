"""Pruebas del chequeo de salud."""

from amorfi import crear_app


def test_salud_responde_que_la_api_esta_viva() -> None:
    cliente = crear_app("pruebas").test_client()

    respuesta = cliente.get("/api/salud")

    assert respuesta.status_code == 200
    assert respuesta.get_json() == {"estado": "ok"}
