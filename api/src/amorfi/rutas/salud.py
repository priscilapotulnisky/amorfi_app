"""Chequeo de salud: responde si la API está viva.

Lo usan los servicios en la nube para saber si tienen que reiniciar la app,
y sirve para comprobar rápido que la API levantó bien.
"""

from flask import Blueprint

salud = Blueprint("salud", __name__)


@salud.get("/salud")
def consultar_salud() -> dict[str, str]:
    return {"estado": "ok"}
