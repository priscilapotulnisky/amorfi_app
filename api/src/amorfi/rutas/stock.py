"""Rutas de stock: cargar la producción y ver cuánto hay (los dos roles)."""

from flask import Blueprint, Response, jsonify
from flask_jwt_extended import get_current_user

from amorfi.autenticacion import requiere_rol
from amorfi.errores import respuesta_de_error
from amorfi.esquemas.stock import DatosDeProduccion, StockDetalle
from amorfi.modelos import Rol, Usuario
from amorfi.rutas.validacion import validar_json
from amorfi.servicios import stock as servicio_stock
from amorfi.servicios.productos import ProductoNoEncontrado

stock = Blueprint("stock", __name__)


def stock_actual() -> list[dict[str, object]]:
    """El stock de cada producto que lo lleva, listo para JSON."""
    return [
        StockDetalle(
            producto_id=s.producto.id,
            nombre=s.producto.nombre,
            categoria=s.producto.categoria,
            cantidad=s.cantidad,
        ).model_dump(mode="json")
        for s in servicio_stock.consultar_stock()
    ]


@stock.get("/stock")
@requiere_rol(Rol.ADMINISTRADOR, Rol.EMPLEADO)
def ver_stock() -> Response:
    """Cuánto hay de cada producto que lleva stock (0 si no hay)."""
    return jsonify(stock_actual())


@stock.post("/produccion")
@requiere_rol(Rol.ADMINISTRADOR, Rol.EMPLEADO)
def cargar_produccion() -> tuple[Response, int]:
    """Suma al stock lo que se cocinó. Responde 201 con el stock actualizado."""
    datos = validar_json(DatosDeProduccion)
    usuario: Usuario = get_current_user()

    items = [
        servicio_stock.ItemDeProduccion(item.producto_id, item.cantidad) for item in datos.items
    ]
    try:
        servicio_stock.cargar_produccion(items, usuario.id)
    except ProductoNoEncontrado as error:
        return respuesta_de_error("producto_no_encontrado", str(error), 400)
    except servicio_stock.ProductoSinStock as error:
        return respuesta_de_error("producto_sin_stock", str(error), 400)
    except servicio_stock.ProductoDesactivado as error:
        return respuesta_de_error("producto_desactivado", str(error), 400)

    return jsonify(stock_actual()), 201
