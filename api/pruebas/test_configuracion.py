"""Pruebas de la configuración: la app no arranca si falta algo importante."""

import pytest

from amorfi import crear_app
from amorfi.configuracion import ErrorDeConfiguracion

CLAVE_LARGA = "x" * 40


def test_en_pruebas_no_hace_falta_ninguna_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SECRET_KEY", raising=False)

    app = crear_app("pruebas")

    assert app.config["TESTING"] is True
    assert app.config["ENTORNO"] == "pruebas"


def test_en_produccion_no_arranca_sin_clave(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SECRET_KEY", raising=False)

    with pytest.raises(ErrorDeConfiguracion, match="Falta la variable de entorno SECRET_KEY"):
        crear_app("produccion")


def test_en_produccion_no_arranca_con_clave_corta(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SECRET_KEY", "corta")

    with pytest.raises(ErrorDeConfiguracion, match="muy corta"):
        crear_app("produccion")


def test_en_produccion_arranca_con_clave_larga(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SECRET_KEY", CLAVE_LARGA)

    app = crear_app("produccion")

    assert app.config["SECRET_KEY"] == CLAVE_LARGA
    assert app.config["TESTING"] is False


def test_sin_entorno_indicado_usa_produccion(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("ENTORNO", raising=False)
    monkeypatch.delenv("SECRET_KEY", raising=False)

    # Si usara desarrollo o pruebas, arrancaría; produccion exige la clave.
    with pytest.raises(ErrorDeConfiguracion):
        crear_app()


def test_entorno_desconocido_da_error_claro() -> None:
    with pytest.raises(ErrorDeConfiguracion, match="Entorno desconocido"):
        crear_app("cualquiera")
