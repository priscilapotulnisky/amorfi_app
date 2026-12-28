"""Rutas de stock: cargar la producción y las salidas (regalos y consumo del personal), y
ver cuánto hay (los dos roles)."""

from flask import Blueprint, Response, jsonify
from flask_jwt_extended import get_current_user

from amorfi.autenticacion import requiere_rol
from amorfi.errores import respuesta_de_error
from amorfi.esquemas.stock import (
    DatosDeProduccion,
    DatosDeSalidaNueva,
    ItemDeSalidaDetalle,
    SalidaDetalle,
    StockDetalle,
)
from amorfi.modelos import Rol, SalidaDeStock, Usuario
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


def detalle_de_salida(salida: SalidaDeStock) -> dict[str, object]:
    """Una salida con sus productos, lista para JSON."""
    return SalidaDetalle(
        id=salida.id,
        creado_en=salida.creado_en,
        usuario_id=salida.usuario_id,
        usuario=salida.usuario.nombre,
        motivo=salida.motivo,
        nota=salida.nota,
        items=[
            ItemDeSalidaDetalle(
                producto_id=producto.id,
                nombre=producto.nombre,
                categoria=producto.categoria,
                cantidad=cantidad,
            )
            for producto, cantidad in servicio_stock.unidades_de_la_salida(salida)
        ],
        anulado=salida.anulado,
        anulado_en=salida.anulado_en,
        anulado_por_id=salida.anulado_por_id,
    ).model_dump(mode="json")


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


# --- Salidas ---


@stock.get("/salidas")
@requiere_rol(Rol.ADMINISTRADOR, Rol.EMPLEADO)
def ver_salidas() -> Response:
    """Las salidas de hoy (anuladas incluidas), en orden de llegada."""
    salidas = servicio_stock.listar_salidas(servicio_stock.hoy_en_argentina())
    return jsonify([detalle_de_salida(salida) for salida in salidas])


@stock.post("/salidas")
@requiere_rol(Rol.ADMINISTRADOR, Rol.EMPLEADO)
def cargar_salida() -> tuple[Response, int]:
    """Resta del stock lo que sale sin venderse (un regalo, consumo del personal)."""
    datos = validar_json(DatosDeSalidaNueva)
    usuario: Usuario = get_current_user()

    items = [
        servicio_stock.ItemDeProduccion(item.producto_id, item.cantidad) for item in datos.items
    ]
    try:
        salida = servicio_stock.cargar_salida(items, datos.motivo, datos.nota, usuario.id)
    except ProductoNoEncontrado as error:
        return respuesta_de_error("producto_no_encontrado", str(error), 400)
    except servicio_stock.ProductoSinStock as error:
        return respuesta_de_error("producto_sin_stock", str(error), 400)
    except servicio_stock.ProductoDesactivado as error:
        return respuesta_de_error("producto_desactivado", str(error), 400)

    return jsonify(detalle_de_salida(salida)), 201


@stock.post("/salidas/<int:id_salida>/anular")
@requiere_rol(Rol.ADMINISTRADOR, Rol.EMPLEADO)
def anular_salida(id_salida: int) -> Response | tuple[Response, int]:
    """Anula una salida (no se borra) y devuelve al stock lo que había restado."""
    usuario: Usuario = get_current_user()
    try:
        salida = servicio_stock.anular_salida(id_salida, usuario.id)
    except servicio_stock.SalidaNoEncontrada as error:
        return respuesta_de_error("salida_no_encontrada", str(error), 404)
    except servicio_stock.SalidaYaAnulada as error:
        return respuesta_de_error("salida_ya_anulada", str(error), 409)

    return jsonify(detalle_de_salida(salida))
