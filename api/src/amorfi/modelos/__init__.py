"""Modelos: las tablas de la base, definidas con SQLAlchemy.

Cada modelo hereda de `Base` (ver extensiones.py). Cuando se agrega o cambia
un modelo, se genera una migración con "flask db migrate".
"""

from amorfi.modelos.caja import Caja, Gasto, Ingreso
from amorfi.modelos.medio_de_pago import MedioDePago, MedioDePrecios
from amorfi.modelos.movimiento_de_stock import MovimientoDeStock, TipoDeMovimiento
from amorfi.modelos.pedido import ItemDePedido, Pedido
from amorfi.modelos.producto import Categoria, Producto
from amorfi.modelos.promo import ComponenteDePromo, Promo, PromoAplicada
from amorfi.modelos.salida_de_stock import MotivoDeSalida, SalidaDeStock
from amorfi.modelos.sesion_cerrada import SesionCerrada
from amorfi.modelos.usuario import Rol, Usuario
from amorfi.modelos.venta import FormaDePizza, ItemDeVenta, TipoDeItem, Venta

__all__ = [
    "Caja",
    "Categoria",
    "ComponenteDePromo",
    "FormaDePizza",
    "Gasto",
    "Ingreso",
    "ItemDePedido",
    "ItemDeVenta",
    "MedioDePago",
    "MedioDePrecios",
    "MotivoDeSalida",
    "MovimientoDeStock",
    "Pedido",
    "Producto",
    "Promo",
    "PromoAplicada",
    "Rol",
    "SalidaDeStock",
    "SesionCerrada",
    "TipoDeItem",
    "TipoDeMovimiento",
    "Usuario",
    "Venta",
]
