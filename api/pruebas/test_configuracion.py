"""Pruebas de la configuración: la app no arranca si falta algo importante."""

import pytest

from amorfi import crear_app
from amorfi.configuracion import ErrorDeConfiguracion

CLAVE_LARGA = "x" * 40
URL_BASE = "postgresql+psycopg://usuario:clave@servidor:5432/amorfi"


@pytest.fixture
def produccion_completa(monkeypatch: pytest.MonkeyPatch) -> pytest.MonkeyPatch:
    """Deja cargadas todas las variables que pide producción. Cada prueba borra o cambia una."""
    monkeypatch.setenv("SECRET_KEY", CLAVE_LARGA)
    monkeypatch.setenv("DATABASE_URL", URL_BASE)
    return monkeypatch


def test_en_pruebas_no_hace_falta_secret_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("SECRET_KEY", raising=False)

    app = crear_app("pruebas")

    assert app.config["TESTING"] is True
    assert app.config["ENTORNO"] == "pruebas"


def test_en_produccion_arranca_con_todo_cargado(produccion_completa: pytest.MonkeyPatch) -> None:
    app = crear_app("produccion")

    assert app.config["SECRET_KEY"] == CLAVE_LARGA
    assert app.config["SQLALCHEMY_DATABASE_URI"] == URL_BASE
    assert app.config["TESTING"] is False


def test_en_produccion_no_arranca_sin_clave(produccion_completa: pytest.MonkeyPatch) -> None:
    produccion_completa.delenv("SECRET_KEY")

    with pytest.raises(ErrorDeConfiguracion, match="Falta la variable de entorno SECRET_KEY"):
        crear_app("produccion")


def test_en_produccion_no_arranca_con_clave_corta(produccion_completa: pytest.MonkeyPatch) -> None:
    produccion_completa.setenv("SECRET_KEY", "corta")

    with pytest.raises(ErrorDeConfiguracion, match="muy corta"):
        crear_app("produccion")


def test_en_produccion_no_arranca_sin_base_de_datos(
    produccion_completa: pytest.MonkeyPatch,
) -> None:
    produccion_completa.delenv("DATABASE_URL")

    with pytest.raises(ErrorDeConfiguracion, match="Falta la variable de entorno DATABASE_URL"):
        crear_app("produccion")


@pytest.mark.parametrize("prefijo", ["postgres://", "postgresql://"])
def test_la_url_de_la_nube_se_adapta_al_driver(
    produccion_completa: pytest.MonkeyPatch, prefijo: str
) -> None:
    produccion_completa.setenv("DATABASE_URL", prefijo + "usuario:clave@servidor:5432/amorfi")

    app = crear_app("produccion")

    assert app.config["SQLALCHEMY_DATABASE_URI"] == URL_BASE


def test_una_base_que_no_es_postgres_se_rechaza(produccion_completa: pytest.MonkeyPatch) -> None:
    produccion_completa.setenv("DATABASE_URL", "sqlite:///amorfi.db")

    with pytest.raises(ErrorDeConfiguracion, match="PostgreSQL"):
        crear_app("produccion")


def test_las_pruebas_no_pueden_usar_una_base_sin_prueba_en_el_nombre(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("DATABASE_URL_PRUEBAS", URL_BASE.replace("/amorfi", "/amorfi_desarrollo"))

    with pytest.raises(ErrorDeConfiguracion, match="'prueba' en el nombre"):
        crear_app("pruebas")


def test_sin_entorno_indicado_usa_produccion(produccion_completa: pytest.MonkeyPatch) -> None:
    produccion_completa.delenv("ENTORNO", raising=False)
    produccion_completa.setenv("SECRET_KEY", "corta")

    # Desarrollo aceptaría una clave corta; solo producción la rechaza.
    with pytest.raises(ErrorDeConfiguracion, match="muy corta"):
        crear_app()


def test_entorno_desconocido_da_error_claro() -> None:
    with pytest.raises(ErrorDeConfiguracion, match="Entorno desconocido"):
        crear_app("cualquiera")
