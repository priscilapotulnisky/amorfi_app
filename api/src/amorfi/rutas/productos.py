"""Rutas del catálogo de productos."""

from flask import Blueprint, Response, jsonify
from flask_jwt_extended import get_current_user

from amorfi.autenticacion import requiere_rol
from amorfi.errores import DatosInvalidos, respuesta_de_error
from amorfi.esquemas.productos import (
    DatosDeCambioDePrecios,
    DatosDeCambioDeProducto,
    DatosDeProductoNuevo,
    ProductoDetalle,
)
from amorfi.modelos import Producto, Rol, Usuario
from amorfi.rutas.validacion import validar_json
from amorfi.servicios import productos as servicio_productos

productos = Blueprint("productos", __name__)


def detalle(producto: Producto) -> dict[str, object]:
    """Los datos de un producto listos para JSON."""
    return ProductoDetalle.model_validate(producto).model_dump(mode="json")


@productos.get("/productos")
@requiere_rol(Rol.ADMINISTRADOR, Rol.EMPLEADO)
def listar_productos() -> Response:
    """El catálogo. El empleado ve solo lo que se puede vender; el administrador, todo."""
    usuario: Usuario = get_current_user()
    solo_activos = usuario.rol is not Rol.ADMINISTRADOR
    lista = servicio_productos.listar_productos(solo_activos)
    return jsonify([detalle(producto) for producto in lista])


@productos.post("/productos")
@requiere_rol(Rol.ADMINISTRADOR)
def crear_producto() -> tuple[Response, int]:
    """Crea un producto. Responde 201 con sus datos, o 409 si ya existe en la categoría."""
    datos = validar_json(DatosDeProductoNuevo)

    try:
        producto = servicio_productos.crear_producto(
            servicio_productos.DatosDeProducto(**datos.model_dump())
        )
    except servicio_productos.ProductoRepetido as error:
        return respuesta_de_error("producto_repetido", str(error), 409)
    except servicio_productos.PrecioInvalido:
        # El esquema ya lo controla; esto es por si algún día dejan de coincidir.
        raise DatosInvalidos(["precio_efectivo", "precio_transferencia"]) from None

    return jsonify(detalle(producto)), 201


@productos.patch("/productos/<int:id_producto>")
@requiere_rol(Rol.ADMINISTRADOR)
def modificar_producto(id_producto: int) -> Response | tuple[Response, int]:
    """Cambia los datos de un producto (solo lo que se mande)."""
    datos = validar_json(DatosDeCambioDeProducto)

    try:
        producto = servicio_productos.modificar_producto(id_producto, **datos.model_dump())
    except servicio_productos.ProductoNoEncontrado as error:
        return respuesta_de_error("producto_no_encontrado", str(error), 404)
    except servicio_productos.CambioDeCategoriaInvalido as error:
        return respuesta_de_error("cambio_de_categoria_invalido", str(error), 409)
    except servicio_productos.ProductoRepetido as error:
        return respuesta_de_error("producto_repetido", str(error), 409)
    except servicio_productos.PrecioInvalido:
        raise DatosInvalidos(["precio_efectivo", "precio_transferencia"]) from None

    return jsonify(detalle(producto))


@productos.patch("/productos/precios")
@requiere_rol(Rol.ADMINISTRADOR)
def cambiar_precios_de_categoria() -> Response:
    """Pone el mismo precio a todos los productos activos de una categoría."""
    datos = validar_json(DatosDeCambioDePrecios)

    try:
        cantidad = servicio_productos.cambiar_precios_de_categoria(
            datos.categoria, datos.precio_efectivo, datos.precio_transferencia
        )
    except servicio_productos.PrecioInvalido:
        raise DatosInvalidos(["precio_efectivo", "precio_transferencia"]) from None

    return jsonify(categoria=datos.categoria.value, productos_actualizados=cantidad)
