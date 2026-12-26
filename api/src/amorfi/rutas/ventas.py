"""Rutas de las ventas: cotizarlas, registrarlas, consultarlas y anularlas (los dos roles)."""

from flask import Blueprint, Response, jsonify
from flask_jwt_extended import get_current_user

from amorfi.autenticacion import requiere_rol
from amorfi.errores import respuesta_de_error
from amorfi.esquemas.historial import FiltrosDeVentasConsulta, pagina_json
from amorfi.esquemas.ventas import (
    CotizacionDetalle,
    DatosDeCotizacion,
    DatosDeVentaNueva,
    ItemCotizado,
    ItemDeProductoNuevo,
    ItemMitiMitiNuevo,
    ItemNuevo,
    PromoAplicadaDetalle,
    VentaDetalle,
)
from amorfi.modelos import Rol, Usuario, Venta
from amorfi.rutas.validacion import validar_consulta, validar_json
from amorfi.servicios import historial
from amorfi.servicios import ventas as servicio_ventas
from amorfi.servicios.precios import ErrorDeVenta

ventas = Blueprint("ventas", __name__)

LOS_DOS_ROLES = (Rol.ADMINISTRADOR, Rol.EMPLEADO)


def detalle(venta: Venta) -> dict[str, object]:
    """Los datos de una venta, con sus ítems, listos para JSON."""
    return VentaDetalle.model_validate(venta).model_dump(mode="json")


def venta_no_encontrada() -> tuple[Response, int]:
    return respuesta_de_error("venta_no_encontrada", "No existe esa venta.", 404)


def a_item_pedido(item: ItemNuevo) -> servicio_ventas.ItemPedido:
    """Pasa un ítem del esquema (lo que llegó por HTTP) al formato del servicio."""
    if isinstance(item, ItemDeProductoNuevo):
        return servicio_ventas.ItemDeProducto(item.producto_id, item.cantidad, item.forma)
    if isinstance(item, ItemMitiMitiNuevo):
        return servicio_ventas.ItemMitiMiti(
            item.producto_id, item.segundo_producto_id, item.cantidad, item.forma
        )
    return servicio_ventas.ItemLibre(item.nombre, item.precio, item.cantidad)


@ventas.post("/ventas/cotizar")
@requiere_rol(*LOS_DOS_ROLES)
def cotizar_venta() -> Response | tuple[Response, int]:
    """Cuánto sale un pedido (con promos y descuento), sin guardar nada.

    El front lo usa para mostrar el total antes de cobrar. Responde 200 con la
    cotización, o 400 con el motivo (los mismos códigos que al registrar la venta).
    """
    datos = validar_json(DatosDeCotizacion)
    try:
        cotizacion = servicio_ventas.cotizar(
            datos.medio_de_precios, [a_item_pedido(item) for item in datos.items], datos.descuento
        )
    except ErrorDeVenta as error:
        return respuesta_de_error(error.codigo, str(error), 400, **error.extra())

    return jsonify(
        CotizacionDetalle(
            medio_de_precios=datos.medio_de_precios,
            subtotal=cotizacion.subtotal,
            descuento_promos=cotizacion.promos.descuento,
            descuento=cotizacion.descuento,
            total=cotizacion.total,
            items=[ItemCotizado.model_validate(item) for item in cotizacion.items],
            promos_aplicadas=[
                PromoAplicadaDetalle(promo_id=p.id, nombre=p.nombre, veces=p.veces, ahorro=p.ahorro)
                for p in cotizacion.promos.aplicadas
            ],
        ).model_dump(mode="json")
    )


@ventas.post("/ventas")
@requiere_rol(*LOS_DOS_ROLES)
def registrar_venta() -> tuple[Response, int]:
    """Registra una venta. Responde 201 con la venta, o 400 con el motivo del rechazo."""
    datos = validar_json(DatosDeVentaNueva)
    usuario: Usuario = get_current_user()

    datos_de_venta = servicio_ventas.DatosDeVenta(
        medio_de_precios=datos.medio_de_precios,
        items=[a_item_pedido(item) for item in datos.items],
        pagado_efectivo=datos.pagado_efectivo,
        pagado_transferencia=datos.pagado_transferencia,
        pagado_credito=datos.pagado_credito,
        descuento=datos.descuento,
        cliente=datos.cliente,
        nota=datos.nota,
    )
    try:
        venta = servicio_ventas.registrar_venta(datos_de_venta, usuario.id)
    except ErrorDeVenta as error:
        # Cada error trae su código (ej.: "pago_invalido"), un mensaje claro y, si hace
        # falta, datos extra.
        return respuesta_de_error(error.codigo, str(error), 400, **error.extra())

    return jsonify(detalle(venta)), 201


@ventas.get("/ventas")
@requiere_rol(*LOS_DOS_ROLES)
def listar_ventas() -> Response:
    """El historial: las ventas en orden de llegada (la más vieja primero), de a páginas.

    Filtros opcionales: desde y hasta (días, incluidos), caja_id e incluir_anuladas.
    """
    filtros = validar_consulta(FiltrosDeVentasConsulta)
    pagina = historial.listar_ventas(historial.FiltrosDeVentas(**filtros.model_dump()))
    return jsonify(
        pagina_json(
            [detalle(venta) for venta in pagina.elementos],
            pagina.total,
            pagina.pagina,
            pagina.por_pagina,
        )
    )


@ventas.get("/ventas/<int:id_venta>")
@requiere_rol(*LOS_DOS_ROLES)
def consultar_venta(id_venta: int) -> Response | tuple[Response, int]:
    """Una venta con sus ítems."""
    try:
        venta = servicio_ventas.consultar_venta(id_venta)
    except servicio_ventas.VentaNoEncontrada:
        return venta_no_encontrada()
    return jsonify(detalle(venta))


@ventas.post("/ventas/<int:id_venta>/anular")
@requiere_rol(*LOS_DOS_ROLES)
def anular_venta(id_venta: int) -> Response | tuple[Response, int]:
    """Anula una venta. Queda registrado quién y cuándo; no se borra nada."""
    usuario: Usuario = get_current_user()
    try:
        venta = servicio_ventas.anular_venta(id_venta, usuario.id)
    except servicio_ventas.VentaNoEncontrada:
        return venta_no_encontrada()
    except servicio_ventas.VentaYaAnulada as error:
        return respuesta_de_error("venta_ya_anulada", str(error), 409)
    except servicio_ventas.VentaDeCajaCerrada as error:
        return respuesta_de_error("caja_cerrada", str(error), 409)
    return jsonify(detalle(venta))
