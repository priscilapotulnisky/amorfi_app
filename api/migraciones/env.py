"""Cómo se conecta Alembic a la base para aplicar las migraciones.

Lo ejecutan los comandos "flask db ..." (migrate, upgrade, downgrade, current).
La dirección de la base NO está acá ni en alembic.ini: se la pide a la app,
que la lee del .env. Así la contraseña queda en un solo lugar.
"""

import logging
from logging.config import fileConfig

from alembic import context
from flask import current_app

# Importar los modelos los registra en db.metadata: así "flask db migrate" ve todas las
# tablas y puede compararlas con la base. Sin esta línea creería que no hay ninguna.
import amorfi.modelos  # noqa: F401

# El objeto de configuración de Alembic (da acceso a los valores de alembic.ini).
config = context.config

# Configura los mensajes (logs) según la sección de logging de alembic.ini.
fileConfig(config.config_file_name)
registro = logging.getLogger("alembic.env")

# La base de datos de nuestra app (el objeto `db` de amorfi/extensiones.py).
db = current_app.extensions["migrate"].db


def obtener_url_de_la_base():
    """La dirección de la base que usa la app, en el formato que pide Alembic."""
    # Los "%" se duplican porque alembic.ini los usa como carácter especial.
    return db.engine.url.render_as_string(hide_password=False).replace("%", "%%")


config.set_main_option("sqlalchemy.url", obtener_url_de_la_base())


def correr_migraciones_sin_conexion():
    """Modo "offline": no se conecta a la base, solo escribe el SQL que ejecutaría.

    Sirve para revisar el SQL de una migración antes de aplicarla
    (flask db upgrade --sql).
    """
    url = config.get_main_option("sqlalchemy.url")
    context.configure(url=url, target_metadata=db.metadata, literal_binds=True)

    with context.begin_transaction():
        context.run_migrations()


def correr_migraciones_con_conexion():
    """Modo normal: se conecta a la base y aplica las migraciones."""

    def no_generar_migraciones_vacias(context, revision, directives):
        # Si "flask db migrate" no encuentra cambios en los modelos,
        # no crea un archivo de migración vacío.
        if getattr(config.cmd_opts, "autogenerate", False):
            script = directives[0]
            if script.upgrade_ops.is_empty():
                directives[:] = []
                registro.info("No se detectaron cambios en las tablas.")

    opciones = current_app.extensions["migrate"].configure_args
    opciones.setdefault("process_revision_directives", no_generar_migraciones_vacias)

    with db.engine.connect() as conexion:
        context.configure(connection=conexion, target_metadata=db.metadata, **opciones)

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    correr_migraciones_sin_conexion()
else:
    correr_migraciones_con_conexion()
