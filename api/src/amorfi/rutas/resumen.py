"""Rutas de resúmenes (solo el administrador)."""

from flask import Blueprint, Response, jsonify

from amorfi.autenticacion import requiere_rol
from amorfi.esquemas.historial import LineaDeResumenDetalle, RangoDeFechas
from amorfi.modelos import Rol
from amorfi.rutas.validacion import validar_consulta
from amorfi.servicios import historial

resumen = Blueprint("resumen", __name__)


@resumen.get("/resumen/productos")
@requiere_rol(Rol.ADMINISTRADOR)
def resumen_por_producto() -> Response:
    """Cuánto se vendió de cada producto entre dos días (incluidos), de más a menos.

    Ej.: /api/resumen/productos?desde=2026-12-01&hasta=2026-12-07
    """
    rango = validar_consulta(RangoDeFechas)
    lineas = historial.resumen_por_producto(rango.desde, rango.hasta)
    return jsonify(
        [
            LineaDeResumenDetalle(
                producto_id=linea.producto_id,
                nombre=linea.nombre,
                categoria=linea.categoria,
                forma=linea.forma,
                unidades=linea.unidades,
                importe=linea.importe,
            ).model_dump(mode="json")
            for linea in lineas
        ]
    )
