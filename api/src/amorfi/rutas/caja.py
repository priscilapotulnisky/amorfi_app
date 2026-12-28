"""Rutas de la caja: abrir, ver, cerrar, gastos, ingresos e historial de cajas.

Todas para los dos roles.
"""

from flask import Blueprint, Response, jsonify
from flask_jwt_extended import get_current_user

from amorfi.autenticacion import requiere_rol
from amorfi.errores import respuesta_de_error
from amorfi.esquemas.caja import (
    CajaDetalle,
    DatosDeApertura,
    DatosDeGastoNuevo,
    DatosDeIngresoNuevo,
    GastoDetalle,
    IngresoDetalle,
)
from amorfi.esquemas.historial import Paginado, pagina_json
from amorfi.modelos import Gasto, Ingreso, Rol, Usuario
from amorfi.rutas.validacion import validar_consulta, validar_json
from amorfi.servicios import caja as servicio_caja
from amorfi.servicios import historial

caja = Blueprint("caja", __name__)

LOS_DOS_ROLES = (Rol.ADMINISTRADOR, Rol.EMPLEADO)


def detalle(resumen: servicio_caja.ResumenDeCaja) -> dict[str, object]:
    """La caja con sus números, sus gastos y sus ingresos, lista para JSON."""
    abierta = resumen.caja
    return CajaDetalle(
        id=abierta.id,
        abierta=abierta.abierta,
        abierta_en=abierta.abierta_en,
        abierta_por_id=abierta.abierta_por_id,
        efectivo_inicial=abierta.efectivo_inicial,
        transferencia_inicial=abierta.transferencia_inicial,
        cerrada_en=abierta.cerrada_en,
        cerrada_por_id=abierta.cerrada_por_id,
        cantidad_de_ventas=resumen.cantidad_de_ventas,
        ventas_efectivo=resumen.ventas_efectivo,
        ventas_transferencia=resumen.ventas_transferencia,
        ventas_credito=resumen.ventas_credito,
        total_vendido=resumen.total_vendido,
        gastos_efectivo=resumen.gastos_efectivo,
        gastos_transferencia=resumen.gastos_transferencia,
        ingresos_efectivo=resumen.ingresos_efectivo,
        ingresos_transferencia=resumen.ingresos_transferencia,
        efectivo_esperado=resumen.efectivo_esperado,
        transferencia_esperada=resumen.transferencia_esperada,
        gastos=[GastoDetalle.model_validate(gasto) for gasto in abierta.gastos],
        ingresos=[IngresoDetalle.model_validate(ingreso) for ingreso in abierta.ingresos],
    ).model_dump(mode="json")


def detalle_de_gasto(gasto: Gasto) -> dict[str, object]:
    return GastoDetalle.model_validate(gasto).model_dump(mode="json")


def detalle_de_ingreso(ingreso: Ingreso) -> dict[str, object]:
    return IngresoDetalle.model_validate(ingreso).model_dump(mode="json")


def sin_caja_abierta(estado: int) -> tuple[Response, int]:
    return respuesta_de_error("no_hay_caja_abierta", str(servicio_caja.NoHayCajaAbierta()), estado)


# --- La caja ---


@caja.post("/caja")
@requiere_rol(*LOS_DOS_ROLES)
def abrir_caja() -> tuple[Response, int]:
    """Abre la caja de la jornada. Responde 201, o 409 si ya hay una abierta."""
    datos = validar_json(DatosDeApertura)
    usuario: Usuario = get_current_user()
    try:
        abierta = servicio_caja.abrir_caja(
            datos.efectivo_inicial, datos.transferencia_inicial, usuario.id
        )
    except servicio_caja.CajaYaAbierta as error:
        return respuesta_de_error("caja_ya_abierta", str(error), 409)
    return jsonify(detalle(servicio_caja.resumir(abierta))), 201


@caja.get("/caja")
@requiere_rol(*LOS_DOS_ROLES)
def ver_caja_abierta() -> Response | tuple[Response, int]:
    """La caja abierta con sus números y sus gastos. 404 si no hay ninguna."""
    try:
        abierta = servicio_caja.caja_abierta()
    except servicio_caja.NoHayCajaAbierta:
        return sin_caja_abierta(404)
    return jsonify(detalle(servicio_caja.resumir(abierta)))


@caja.post("/caja/cerrar")
@requiere_rol(*LOS_DOS_ROLES)
def cerrar_caja() -> Response | tuple[Response, int]:
    """Cierra la caja abierta y devuelve la foto de sus números."""
    usuario: Usuario = get_current_user()
    try:
        resumen = servicio_caja.cerrar_caja(usuario.id)
    except servicio_caja.NoHayCajaAbierta:
        return sin_caja_abierta(409)
    return jsonify(detalle(resumen))


# --- Gastos ---


@caja.post("/gastos")
@requiere_rol(*LOS_DOS_ROLES)
def cargar_gasto() -> tuple[Response, int]:
    """Anota un gasto en la caja abierta. 409 si no hay ninguna."""
    datos = validar_json(DatosDeGastoNuevo)
    usuario: Usuario = get_current_user()
    try:
        gasto = servicio_caja.cargar_gasto(datos.descripcion, datos.monto, datos.medio, usuario.id)
    except servicio_caja.NoHayCajaAbierta:
        return sin_caja_abierta(409)
    return jsonify(detalle_de_gasto(gasto)), 201


@caja.post("/gastos/<int:id_gasto>/anular")
@requiere_rol(*LOS_DOS_ROLES)
def anular_gasto(id_gasto: int) -> Response | tuple[Response, int]:
    """Anula un gasto (no se borra). Solo si su caja sigue abierta."""
    usuario: Usuario = get_current_user()
    try:
        gasto = servicio_caja.anular_gasto(id_gasto, usuario.id)
    except servicio_caja.GastoNoEncontrado as error:
        return respuesta_de_error("gasto_no_encontrado", str(error), 404)
    except servicio_caja.GastoYaAnulado as error:
        return respuesta_de_error("gasto_ya_anulado", str(error), 409)
    except servicio_caja.CajaCerrada as error:
        return respuesta_de_error("caja_cerrada", str(error), 409)
    return jsonify(detalle_de_gasto(gasto))


# --- Ingresos ---


@caja.post("/ingresos")
@requiere_rol(*LOS_DOS_ROLES)
def cargar_ingreso() -> tuple[Response, int]:
    """Anota plata que entra a la caja abierta sin ser una venta. 409 si no hay ninguna."""
    datos = validar_json(DatosDeIngresoNuevo)
    usuario: Usuario = get_current_user()
    try:
        ingreso = servicio_caja.cargar_ingreso(
            datos.descripcion, datos.monto, datos.medio, usuario.id
        )
    except servicio_caja.NoHayCajaAbierta:
        return sin_caja_abierta(409)
    return jsonify(detalle_de_ingreso(ingreso)), 201


@caja.post("/ingresos/<int:id_ingreso>/anular")
@requiere_rol(*LOS_DOS_ROLES)
def anular_ingreso(id_ingreso: int) -> Response | tuple[Response, int]:
    """Anula un ingreso (no se borra). Solo si su caja sigue abierta."""
    usuario: Usuario = get_current_user()
    try:
        ingreso = servicio_caja.anular_ingreso(id_ingreso, usuario.id)
    except servicio_caja.IngresoNoEncontrado as error:
        return respuesta_de_error("ingreso_no_encontrado", str(error), 404)
    except servicio_caja.IngresoYaAnulado as error:
        return respuesta_de_error("ingreso_ya_anulado", str(error), 409)
    except servicio_caja.CajaCerrada as error:
        return respuesta_de_error("caja_cerrada", str(error), 409)
    return jsonify(detalle_de_ingreso(ingreso))


# --- Historial de cajas ---


@caja.get("/cajas")
@requiere_rol(*LOS_DOS_ROLES)
def listar_cajas() -> Response:
    """Las cajas (abierta y cerradas) con sus números, de la más nueva a la más vieja."""
    paginado = validar_consulta(Paginado)
    pagina = historial.listar_cajas(paginado.pagina, paginado.por_pagina)
    return jsonify(
        pagina_json(
            [detalle(resumen) for resumen in pagina.elementos],
            pagina.total,
            pagina.pagina,
            pagina.por_pagina,
        )
    )


@caja.get("/cajas/<int:id_caja>")
@requiere_rol(*LOS_DOS_ROLES)
def ver_caja(id_caja: int) -> Response | tuple[Response, int]:
    """Una caja cualquiera (abierta o cerrada) con sus números y sus gastos."""
    try:
        resumen = servicio_caja.consultar_caja(id_caja)
    except servicio_caja.CajaNoEncontrada as error:
        return respuesta_de_error("caja_no_encontrada", str(error), 404)
    return jsonify(detalle(resumen))
