"""Rutas de los pedidos por cobrar: guardarlos, listarlos, editarlos, cancelarlos y
cobrarlos (los dos roles)."""

from flask import Blueprint, Response, jsonify
from flask_jwt_extended import get_current_user

from amorfi.autenticacion import requiere_rol
from amorfi.errores import respuesta_de_error
from amorfi.esquemas.pedidos import DatosDeCobro, DatosDePedidoNuevo, PedidoCobrado, PedidoDetalle
from amorfi.esquemas.ventas import VentaDetalle
from amorfi.modelos import Pedido, Rol, Usuario
from amorfi.rutas.validacion import validar_json
from amorfi.rutas.ventas import a_item_pedido
from amorfi.servicios import pedidos as servicio_pedidos
from amorfi.servicios.precios import ErrorDeVenta

pedidos = Blueprint("pedidos", __name__)

LOS_DOS_ROLES = (Rol.ADMINISTRADOR, Rol.EMPLEADO)


def detalle(pedido: Pedido) -> dict[str, object]:
    return PedidoDetalle.model_validate(pedido).model_dump(mode="json")


def datos_del_pedido(datos: DatosDePedidoNuevo) -> servicio_pedidos.DatosDePedido:
    return servicio_pedidos.DatosDePedido(
        items=[a_item_pedido(item) for item in datos.items],
        cliente=datos.cliente,
        nota=datos.nota,
    )


def error_del_pedido(error: Exception) -> tuple[Response, int]:
    """La respuesta para cada error de los pedidos."""
    if isinstance(error, servicio_pedidos.PedidoNoEncontrado):
        return respuesta_de_error("pedido_no_encontrado", str(error), 404)
    if isinstance(error, servicio_pedidos.PedidoCerrado):
        return respuesta_de_error("pedido_cerrado", str(error), 409)
    if isinstance(error, ErrorDeVenta):
        return respuesta_de_error(error.codigo, str(error), 400, **error.extra())
    raise error


@pedidos.get("/pedidos")
@requiere_rol(*LOS_DOS_ROLES)
def listar_pedidos() -> Response:
    """Los pedidos por cobrar, del más viejo al más nuevo."""
    return jsonify([detalle(pedido) for pedido in servicio_pedidos.listar_pendientes()])


@pedidos.post("/pedidos")
@requiere_rol(*LOS_DOS_ROLES)
def guardar_pedido() -> tuple[Response, int]:
    """Guarda un pedido sin cobrar y reserva su stock. No necesita caja abierta."""
    datos = validar_json(DatosDePedidoNuevo)
    usuario: Usuario = get_current_user()
    try:
        pedido = servicio_pedidos.guardar_pedido(datos_del_pedido(datos), usuario.id)
    except ErrorDeVenta as error:
        return error_del_pedido(error)
    return jsonify(detalle(pedido)), 201


@pedidos.put("/pedidos/<int:id_pedido>")
@requiere_rol(*LOS_DOS_ROLES)
def editar_pedido(id_pedido: int) -> Response | tuple[Response, int]:
    """Reemplaza los ítems, el cliente y la nota de un pedido pendiente."""
    datos = validar_json(DatosDePedidoNuevo)
    usuario: Usuario = get_current_user()
    try:
        pedido = servicio_pedidos.editar_pedido(id_pedido, datos_del_pedido(datos), usuario.id)
    except (
        servicio_pedidos.PedidoNoEncontrado,
        servicio_pedidos.PedidoCerrado,
        ErrorDeVenta,
    ) as error:
        return error_del_pedido(error)
    return jsonify(detalle(pedido))


@pedidos.post("/pedidos/<int:id_pedido>/cancelar")
@requiere_rol(*LOS_DOS_ROLES)
def cancelar_pedido(id_pedido: int) -> Response | tuple[Response, int]:
    """Cancela un pedido pendiente (no se borra) y libera su stock."""
    usuario: Usuario = get_current_user()
    try:
        pedido = servicio_pedidos.cancelar_pedido(id_pedido, usuario.id)
    except (servicio_pedidos.PedidoNoEncontrado, servicio_pedidos.PedidoCerrado) as error:
        return error_del_pedido(error)
    return jsonify(detalle(pedido))


@pedidos.post("/pedidos/<int:id_pedido>/cobrar")
@requiere_rol(*LOS_DOS_ROLES)
def cobrar_pedido(id_pedido: int) -> Response | tuple[Response, int]:
    """Cobra un pedido: lo convierte en una venta de la caja abierta.

    Responde 201 con el pedido y la venta, o 400 con los mismos códigos que al vender.
    """
    datos = validar_json(DatosDeCobro)
    usuario: Usuario = get_current_user()
    cobro = servicio_pedidos.DatosDeCobro(**datos.model_dump())
    try:
        pedido, venta = servicio_pedidos.cobrar_pedido(id_pedido, cobro, usuario.id)
    except (
        servicio_pedidos.PedidoNoEncontrado,
        servicio_pedidos.PedidoCerrado,
        ErrorDeVenta,
    ) as error:
        return error_del_pedido(error)
    cobrado = PedidoCobrado(
        pedido=PedidoDetalle.model_validate(pedido), venta=VentaDetalle.model_validate(venta)
    )
    return jsonify(cobrado.model_dump(mode="json")), 201
