"""Pruebas de la configuración de las sesiones con JWT."""

from datetime import timedelta

from flask import Flask


def test_la_extension_jwt_esta_registrada(app: Flask) -> None:
    assert "flask-jwt-extended" in app.extensions


def test_los_tokens_viajan_en_cookies_seguras(app: Flask) -> None:
    assert app.config["JWT_TOKEN_LOCATION"] == "cookies"  # noqa: S105 (no es una clave)
    assert app.config["JWT_COOKIE_SECURE"] is True
    assert app.config["JWT_COOKIE_SAMESITE"] == "Strict"
    assert app.config["JWT_COOKIE_CSRF_PROTECT"] is True


def test_duracion_de_los_tokens(app: Flask) -> None:
    assert app.config["JWT_ACCESS_TOKEN_EXPIRES"] == timedelta(minutes=15)
    assert app.config["JWT_REFRESH_TOKEN_EXPIRES"] == timedelta(hours=12)
