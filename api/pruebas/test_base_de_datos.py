"""Pruebas de la conexión con la base de datos."""

from sqlalchemy import text

from amorfi import crear_app
from amorfi.extensiones import db


def test_la_app_se_conecta_a_la_base_de_pruebas() -> None:
    app = crear_app("pruebas")

    # "app_context": le dice a Flask con qué app estamos trabajando fuera de un pedido.
    with app.app_context():
        base = db.session.execute(text("SELECT current_database()")).scalar_one()

    assert base == "amorfi_pruebas"
