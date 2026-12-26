"""Acceso a las tablas de ventas. La única parte de la app que las lee o las escribe."""

from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import ColumnElement, func, select
from sqlalchemy.orm import selectinload

from amorfi.extensiones import db
from amorfi.modelos import FormaDePizza, ItemDeVenta, TipoDeItem, Venta


@dataclass(frozen=True)
class ItemsVendidos:
    """Ítems iguales sumados: mismo tipo, mismos productos, mismo nombre y misma forma."""

    tipo: TipoDeItem
    producto_id: int | None
    segundo_producto_id: int | None
    nombre: str
    cantidad: int
    importe: int
    forma: FormaDePizza | None = None  # en las pizzas (vacía en las ventas de antes)


@dataclass(frozen=True)
class TotalesDeVentas:
    cantidad: int
    efectivo: int  # lo cobrado en efectivo
    transferencia: int  # lo cobrado por transferencia
    credito: int = 0  # lo cobrado con crédito (entra a Mercado Pago)


def buscar_por_id(id_venta: int) -> Venta | None:
    """La venta con ese id (con sus ítems), o None si no existe."""
    return db.session.get(Venta, id_venta)


def agregar(venta: Venta) -> Venta:
    """Agrega una venta nueva, con sus ítems, y la envía a la base (sin confirmar)."""
    db.session.add(venta)
    db.session.flush()
    return venta


def totales_por_caja(ids_de_cajas: set[int]) -> dict[int, TotalesDeVentas]:
    """Para cada caja: cuántas ventas hubo y cuánto se cobró en cada medio (sin las
    anuladas). Una sola consulta para todas. Una caja sin ventas no aparece."""
    consulta = (
        select(
            Venta.caja_id,
            func.count(Venta.id),
            func.sum(Venta.pagado_efectivo),
            func.sum(Venta.pagado_transferencia),
            func.sum(Venta.pagado_credito),
        )
        .where(Venta.caja_id.in_(ids_de_cajas), Venta.anulada_en.is_(None))
        .group_by(Venta.caja_id)
    )
    return {
        caja_id: TotalesDeVentas(int(cantidad), int(efectivo), int(transferencia), int(credito))
        for caja_id, cantidad, efectivo, transferencia, credito in db.session.execute(consulta)
    }


def listar(
    desde: datetime | None,
    hasta: datetime | None,
    caja_id: int | None,
    incluir_anuladas: bool,
    salteo: int,
    limite: int,
) -> tuple[list[Venta], int]:
    """Una página de ventas, en orden de llegada (la más vieja primero), y cuántas hay.

    desde incluido, hasta excluido. Trae los ítems y las promos de todas juntas (sin una
    consulta por venta).
    """
    condiciones = []
    if desde is not None:
        condiciones.append(Venta.creada_en >= desde)
    if hasta is not None:
        condiciones.append(Venta.creada_en < hasta)
    if caja_id is not None:
        condiciones.append(Venta.caja_id == caja_id)
    if not incluir_anuladas:
        condiciones.append(Venta.anulada_en.is_(None))

    total = db.session.scalar(select(func.count(Venta.id)).where(*condiciones)) or 0
    consulta = (
        select(Venta)
        .where(*condiciones)
        .order_by(Venta.creada_en, Venta.id)
        .offset(salteo)
        .limit(limite)
        .options(selectinload(Venta.items), selectinload(Venta.promos_aplicadas))
    )
    return list(db.session.scalars(consulta)), total


def items_vendidos(desde: datetime | None, hasta: datetime | None) -> list[ItemsVendidos]:
    """Los ítems de las ventas vigentes del período, sumados en la base (desde incluido,
    hasta excluido): una fila por cada combinación distinta, no una por ítem."""
    condiciones: list[ColumnElement[bool]] = [Venta.anulada_en.is_(None)]
    if desde is not None:
        condiciones.append(Venta.creada_en >= desde)
    if hasta is not None:
        condiciones.append(Venta.creada_en < hasta)

    columnas = (
        ItemDeVenta.tipo,
        ItemDeVenta.producto_id,
        ItemDeVenta.segundo_producto_id,
        ItemDeVenta.nombre,
        ItemDeVenta.forma,
    )
    consulta = (
        select(*columnas, func.sum(ItemDeVenta.cantidad), func.sum(ItemDeVenta.subtotal))
        .join(Venta, ItemDeVenta.venta_id == Venta.id)
        .where(*condiciones)
        .group_by(*columnas)
    )
    return [
        ItemsVendidos(tipo, producto_id, segundo_id, nombre, int(cantidad), int(importe), forma)
        for tipo, producto_id, segundo_id, nombre, forma, cantidad, importe in db.session.execute(
            consulta
        )
    ]
