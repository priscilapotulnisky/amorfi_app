"""Rutas de las promos: listarlas (los dos roles), crearlas y cambiarlas (administrador)."""

from flask import Blueprint, Response, jsonify
from flask_jwt_extended import get_current_user

from amorfi.autenticacion import requiere_rol
from amorfi.errores import DatosInvalidos, respuesta_de_error
from amorfi.esquemas.promos import (
    ComponenteDetalle,
    DatosDeCambioDePromo,
    DatosDePromoNueva,
    PromoDetalle,
)
from amorfi.modelos import Promo, Rol, Usuario
from amorfi.rutas.validacion import validar_json
from amorfi.servicios import catalogo_de_promos as servicio_promos
from amorfi.servicios.productos import PrecioInvalido

promos = Blueprint("promos", __name__)


def detalle(promo: Promo) -> dict[str, object]:
    """Los datos de una promo, con lo que lleva, listos para JSON."""
    return PromoDetalle(
        id=promo.id,
        nombre=promo.nombre,
        descripcion=servicio_promos.describir_promo(promo),
        precio_efectivo=promo.precio_efectivo,
        precio_transferencia=promo.precio_transferencia,
        activo=promo.activo,
        componentes=[
            ComponenteDetalle(producto_id=c.producto_id, categoria=c.categoria, cantidad=c.cantidad)
            for c in promo.componentes
        ],
    ).model_dump(mode="json")


@promos.get("/promos")
@requiere_rol(Rol.ADMINISTRADOR, Rol.EMPLEADO)
def listar_promos() -> Response:
    """Las promos. El empleado ve solo las activas; el administrador, todas."""
    usuario: Usuario = get_current_user()
    solo_activas = usuario.rol is not Rol.ADMINISTRADOR
    return jsonify([detalle(promo) for promo in servicio_promos.listar_promos(solo_activas)])


@promos.post("/promos")
@requiere_rol(Rol.ADMINISTRADOR)
def crear_promo() -> tuple[Response, int]:
    """Crea una promo. Responde 201 con sus datos, o 409 si ya existe o no se puede armar."""
    datos = validar_json(DatosDePromoNueva)

    try:
        promo = servicio_promos.crear_promo(
            datos.nombre,
            datos.precio_efectivo,
            datos.precio_transferencia,
            [servicio_promos.ComponenteNuevo(**c.model_dump()) for c in datos.componentes],
        )
    except servicio_promos.PromoRepetida as error:
        return respuesta_de_error("promo_repetida", str(error), 409)
    except servicio_promos.ComponenteInvalido as error:
        return respuesta_de_error("componente_invalido", str(error), 409)
    except PrecioInvalido:
        raise DatosInvalidos(["precio_efectivo", "precio_transferencia"]) from None

    return jsonify(detalle(promo)), 201


@promos.patch("/promos/<int:id_promo>")
@requiere_rol(Rol.ADMINISTRADOR)
def modificar_promo(id_promo: int) -> Response | tuple[Response, int]:
    """Cambia los precios o el estado de una promo (solo lo que se mande)."""
    datos = validar_json(DatosDeCambioDePromo)

    try:
        # exclude_unset: solo los campos que llegaron (así se distingue "no se mandó"
        # de "se mandó null" en el precio por transferencia).
        promo = servicio_promos.modificar_promo(id_promo, **datos.model_dump(exclude_unset=True))
    except servicio_promos.PromoNoEncontrada as error:
        return respuesta_de_error("promo_no_encontrada", str(error), 404)
    except PrecioInvalido:
        raise DatosInvalidos(["precio_efectivo", "precio_transferencia"]) from None

    return jsonify(detalle(promo))
