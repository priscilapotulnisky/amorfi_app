"""Pruebas de lo que la app necesita en la nube: servir el front y estar detrás de un proxy."""

from pathlib import Path

import pytest
from flask import Flask, request
from flask.testing import FlaskClient

from amorfi import crear_app
from amorfi.front import POLITICA_DEL_FRONT, servir_front
from amorfi.seguridad import CABECERAS_DE_SEGURIDAD


@pytest.fixture
def produccion(monkeypatch: pytest.MonkeyPatch) -> Flask:
    """Una app de producción (no se conecta a la base mientras no se la use)."""
    monkeypatch.setenv("SECRET_KEY", "x" * 40)
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://usuario:clave@servidor:5432/amorfi")
    return crear_app("produccion")


@pytest.fixture
def cliente_con_front(tmp_path: Path) -> FlaskClient:
    """Una app con un front armado de mentira: index.html, un asset y un ícono."""
    (tmp_path / "assets").mkdir()
    (tmp_path / "index.html").write_text("<p>Amorfi</p>", encoding="utf-8")
    (tmp_path / "assets" / "index-abc123.js").write_text("console.log(1)", encoding="utf-8")
    (tmp_path / "favicon.png").write_bytes(b"png")
    # Un archivo afuera de la carpeta del front, que nunca se tiene que poder pedir.
    (tmp_path.parent / "secreto.txt").write_text("no", encoding="utf-8")

    app = crear_app("pruebas")
    servir_front(app, tmp_path)
    return app.test_client()


def test_la_raiz_y_las_pantallas_devuelven_el_index(cliente_con_front: FlaskClient) -> None:
    for ruta in ["/", "/vender", "/historial/cajas"]:
        respuesta = cliente_con_front.get(ruta)
        assert respuesta.status_code == 200, ruta
        assert respuesta.get_data(as_text=True) == "<p>Amorfi</p>"
        # El index siempre se revisa: así se ve enseguida una versión nueva.
        assert respuesta.headers["Cache-Control"] == "no-cache"


def test_los_archivos_se_sirven_y_los_assets_se_guardan_un_anio(
    cliente_con_front: FlaskClient,
) -> None:
    asset = cliente_con_front.get("/assets/index-abc123.js")
    icono = cliente_con_front.get("/favicon.png")

    assert asset.get_data(as_text=True) == "console.log(1)"
    assert "max-age=31536000" in asset.headers["Cache-Control"]
    assert icono.get_data() == b"png"
    assert icono.headers["Cache-Control"] == "no-cache"


def test_el_front_tiene_su_politica_y_las_demas_cabeceras(cliente_con_front: FlaskClient) -> None:
    respuesta = cliente_con_front.get("/vender")

    assert respuesta.headers["Content-Security-Policy"] == POLITICA_DEL_FRONT
    assert respuesta.headers["X-Frame-Options"] == CABECERAS_DE_SEGURIDAD["X-Frame-Options"]
    assert respuesta.headers["X-Content-Type-Options"] == "nosniff"


def test_la_api_sigue_igual_con_el_front(cliente_con_front: FlaskClient) -> None:
    salud = cliente_con_front.get("/api/salud")
    no_existe = cliente_con_front.get("/api/no-existe")

    assert salud.status_code == 200
    assert (
        salud.headers["Content-Security-Policy"]
        == CABECERAS_DE_SEGURIDAD["Content-Security-Policy"]
    )
    assert salud.headers["Cache-Control"] == "no-store"
    # Una ruta de la API que no existe no devuelve la página: devuelve el error en JSON.
    assert no_existe.status_code == 404
    assert no_existe.get_json()["error"]["codigo"] == "no_encontrado"


def test_no_se_puede_salir_de_la_carpeta_del_front(cliente_con_front: FlaskClient) -> None:
    for ruta in ["/../secreto.txt", "/%2e%2e/secreto.txt", "/assets/../../secreto.txt"]:
        respuesta = cliente_con_front.get(ruta)
        # Nunca devuelve el archivo de afuera: a lo sumo, la página del front.
        assert respuesta.get_data(as_text=True) in ("<p>Amorfi</p>", ""), ruta


def test_solo_produccion_sirve_el_front(produccion: Flask) -> None:
    assert produccion.config["SERVIR_FRONT"] is True
    assert crear_app("pruebas").config["SERVIR_FRONT"] is False


# Lo que mandan los intermediarios de Render (como se vio en sus logs): quien pide, después
# Cloudflare y por último el proxy interno de Render.
CLIENTE = "200.1.2.3"
CLOUDFLARE = "172.71.146.113"
RENDER = "10.25.77.91"
CADENA = f"{CLIENTE}, {CLOUDFLARE}, {RENDER}"


def quien_soy(app: Flask, cabeceras: dict[str, str]) -> dict[str, str]:
    """Lo que la app ve de quien pide (una ruta solo para estas pruebas)."""

    @app.get("/api/quien-soy")
    def ver() -> dict[str, str]:
        return {"ip": request.remote_addr or "", "esquema": request.scheme}

    respuesta: dict[str, str] = (
        app.test_client().get("/api/quien-soy", headers=cabeceras).get_json()
    )
    return respuesta


def test_en_produccion_se_usa_la_ip_real_detras_de_cloudflare_y_render(produccion: Flask) -> None:
    visto = quien_soy(produccion, {"X-Forwarded-For": CADENA, "X-Forwarded-Proto": "https"})

    # La de quien pide: ni la de Cloudflare (cambia en cada pedido) ni la de Render (es la
    # misma para todos).
    assert visto == {"ip": CLIENTE, "esquema": "https"}


def test_una_ip_falsa_que_manda_alguien_no_se_usa(produccion: Flask) -> None:
    # Alguien manda su propio X-Forwarded-For para hacerse pasar por otro: Cloudflare
    # agrega la dirección real después, y esa es la que cuenta.
    visto = quien_soy(produccion, {"X-Forwarded-For": f"1.1.1.1, {CADENA}"})

    assert visto["ip"] == CLIENTE


def test_fuera_de_produccion_no_se_cree_en_esas_cabeceras() -> None:
    app = crear_app("pruebas")

    @app.get("/api/quien-soy")
    def quien_soy() -> dict[str, str]:
        return {"ip": request.remote_addr or ""}

    respuesta = app.test_client().get("/api/quien-soy", headers={"X-Forwarded-For": CADENA})

    assert respuesta.get_json()["ip"] not in (CLIENTE, CLOUDFLARE, RENDER)
