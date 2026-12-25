"""Extensiones de Flask que usa toda la app: la base de datos y sus migraciones.

Se crean acá "sueltas", sin app, y se conectan a cada app en crear_app().
Así los modelos y repositorios pueden importar `db` sin depender de una app concreta.
"""

from pathlib import Path

from flask import Flask
from flask_jwt_extended import JWTManager
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_migrate import Migrate
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import MetaData
from sqlalchemy.orm import DeclarativeBase

# Nombres fijos para índices y restricciones de la base (claves, únicos, etc.).
# Sin esto, PostgreSQL inventa nombres al azar y después las migraciones
# no pueden encontrarlos para modificarlos.
CONVENCION_DE_NOMBRES = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    """Clase madre de todos los modelos (las tablas)."""

    metadata = MetaData(naming_convention=CONVENCION_DE_NOMBRES)


db = SQLAlchemy(model_class=Base)

# Migraciones (Alembic): el historial de cambios de las tablas.
# La carpeta es api/migraciones (tres niveles arriba de este archivo).
CARPETA_MIGRACIONES = Path(__file__).resolve().parents[2] / "migraciones"
migraciones = Migrate(directory=str(CARPETA_MIGRACIONES))

# Las sesiones con JWT (la configuración está en configuracion.py).
jwt = JWTManager()

# El límite de intentos. Cuenta por dirección de internet (IP) de quien hace el pedido.
# Sin límites generales: cada ruta que lo necesite pone el suyo.
limitador = Limiter(key_func=get_remote_address)


def iniciar_extensiones(app: Flask) -> None:
    """Conecta las extensiones a la app."""
    # pool_pre_ping: antes de usar una conexión guardada, comprueba que siga viva.
    # Evita errores cuando la base corta conexiones que quedaron inactivas.
    app.config.setdefault("SQLALCHEMY_ENGINE_OPTIONS", {"pool_pre_ping": True})
    db.init_app(app)
    migraciones.init_app(app, db)
    jwt.init_app(app)
    limitador.init_app(app)
