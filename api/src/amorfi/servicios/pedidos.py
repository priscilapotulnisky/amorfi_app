"""Casos de uso de los pedidos por cobrar: guardarlos, editarlos, cancelarlos y cobrarlos.

Un pedido se anota sin saber cómo se va a pagar (ej.: por WhatsApp). No tiene precios:
se calculan al cobrarlo, con el medio con que se paga, y ahí se convierte en una venta.
Su stock se reserva al guardarlo y se libera al editarlo, cancelarlo o cobrarlo.
Guardarlo no necesita caja abierta; cobrarlo, sí.

Los bloqueos van siempre en el mismo orden (pedido, caja, productos por id), como en las
ventas, para que dos operaciones no queden esperándose entre sí.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime

from amorfi.modelos import ItemDePedido, MedioDePrecios, Pedido, TipoDeItem, Venta
from amorfi.repositorios import pedidos, productos, transaccion
from amorfi.servicios import stock
from amorfi.servicios.precios import ErrorDeVenta
from amorfi.servicios.ventas import (
    DatosDeVenta,
    ItemDeProducto,
    ItemLibre,
    ItemMitiMiti,
    ItemPedido,
    VentaSinItems,
    armar_cotizacion,
    caja_para_vender,
    guardar_venta,
    texto_opcional,
)

# --- Errores ---


class PedidoNoEncontrado(Exception):
    def __init__(self) -> None:
        super().__init__("No existe ese pedido.")


class PedidoCerrado(Exception):
    """El pedido ya se cobró o se canceló: ya no se puede tocar."""

    def __init__(self, pedido: Pedido) -> None:
        estado = "cobró" if pedido.cobrado_en is not None else "canceló"
        super().__init__(f"Ese pedido ya se {estado}.")


# --- Lo que llega ---


@dataclass(frozen=True)
class DatosDePedido:
    items: Sequence[ItemPedido]
    cliente: str | None = None
    nota: str | None = None


@dataclass(frozen=True)
class DatosDeCobro:
    medio_de_precios: MedioDePrecios
    pagado_efectivo: int
    pagado_transferencia: int
    pagado_credito: int = 0
    descuento: int = 0


# --- Ítems: del pedido guardado a lo que entiende la venta, y al revés ---


def a_item_de_pedido(item: ItemPedido) -> ItemDePedido:
    match item:
        case ItemDeProducto():
            return ItemDePedido(
                tipo=TipoDeItem.PRODUCTO,
                producto_id=item.producto_id,
                forma=item.forma,
                cantidad=item.cantidad,
            )
        case ItemMitiMiti():
            return ItemDePedido(
                tipo=TipoDeItem.MITI_MITI,
                producto_id=item.producto_id,
                segundo_producto_id=item.segundo_producto_id,
                forma=item.forma,
                cantidad=item.cantidad,
            )
        case ItemLibre():
            return ItemDePedido(
                tipo=TipoDeItem.LIBRE,
                nombre=texto_opcional(item.nombre),
                precio=item.precio,
                cantidad=item.cantidad,
            )


def items_del_pedido(pedido: Pedido) -> list[ItemPedido]:
    """Los ítems guardados, en el formato con que se cotiza y se vende."""
    items: list[ItemPedido] = []
    for item in pedido.items:
        if item.tipo is TipoDeItem.PRODUCTO and item.producto_id is not None:
            items.append(ItemDeProducto(item.producto_id, item.cantidad, item.forma))
        elif (
            item.tipo is TipoDeItem.MITI_MITI
            and item.producto_id is not None
            and item.segundo_producto_id is not None
        ):
            items.append(
                ItemMitiMiti(item.producto_id, item.segundo_producto_id, item.cantidad, item.forma)
            )
        elif item.nombre is not None and item.precio is not None:
            items.append(ItemLibre(item.nombre, item.precio, item.cantidad))
    return items


def unidades_a_reservar(items: Sequence[ItemPedido]) -> dict[int, int]:
    """Controla los ítems como en una venta (productos activos, pizzas con su forma, miti
    miti de pizzas...) y devuelve cuántas unidades con stock lleva: {id: unidades}.

    Lanza un ErrorDeVenta si algo no está bien. Los precios no importan: se usan los de
    efectivo solo para poder armar los ítems.
    """
    if not items:
        raise VentaSinItems()
    cotizacion, disponibles = armar_cotizacion(MedioDePrecios.EFECTIVO, items, 0)
    return stock.unidades_que_llevan_stock(cotizacion.items, disponibles)


# --- Casos de uso ---


def listar_pendientes() -> list[Pedido]:
    """Los pedidos por cobrar, del más viejo al más nuevo."""
    return pedidos.listar_pendientes()


def pedido_pendiente(id_pedido: int) -> Pedido:
    """El pedido, bloqueado. Lanza PedidoNoEncontrado o PedidoCerrado."""
    pedido = pedidos.buscar_por_id(id_pedido, bloquear=True)
    if pedido is None:
        raise PedidoNoEncontrado()
    if not pedido.pendiente:
        raise PedidoCerrado(pedido)
    return pedido


def guardar_pedido(datos: DatosDePedido, usuario_id: int) -> Pedido:
    """Guarda un pedido nuevo y reserva su stock. No necesita caja abierta.

    Lanza un ErrorDeVenta si algún ítem no está bien (y no se guarda nada).
    """
    unidades = unidades_a_reservar(datos.items)
    pedido = pedidos.agregar(
        Pedido(
            usuario_id=usuario_id,
            cliente=texto_opcional(datos.cliente),
            nota=texto_opcional(datos.nota),
            items=[a_item_de_pedido(item) for item in datos.items],
        )
    )
    stock.reservar_pedido(pedido.id, unidades, usuario_id)
    transaccion.confirmar()
    return pedido


def editar_pedido(id_pedido: int, datos: DatosDePedido, usuario_id: int) -> Pedido:
    """Reemplaza los ítems, el cliente y la nota de un pedido pendiente.

    Libera lo que tenía reservado y reserva lo nuevo. Lanza PedidoNoEncontrado,
    PedidoCerrado o un ErrorDeVenta (y no cambia nada).
    """
    pedido = pedido_pendiente(id_pedido)
    try:
        unidades = unidades_a_reservar(datos.items)
        # Los productos de antes y los de ahora, todos juntos y en orden.
        productos.bloquear(set(stock.reservado_por_el_pedido(pedido.id)) | set(unidades))
        stock.liberar_pedido(pedido.id, usuario_id)
        stock.reservar_pedido(pedido.id, unidades, usuario_id)
    except ErrorDeVenta:
        transaccion.deshacer()
        raise
    pedido.items = [a_item_de_pedido(item) for item in datos.items]
    pedido.cliente = texto_opcional(datos.cliente)
    pedido.nota = texto_opcional(datos.nota)
    pedidos.guardar_cambios()
    transaccion.confirmar()
    return pedido


def cancelar_pedido(id_pedido: int, usuario_id: int) -> Pedido:
    """Cancela un pedido pendiente (no se borra) y libera su stock."""
    pedido = pedido_pendiente(id_pedido)
    productos.bloquear(set(stock.reservado_por_el_pedido(pedido.id)))
    stock.liberar_pedido(pedido.id, usuario_id)
    pedido.cancelado_en = datetime.now(UTC)
    pedido.cancelado_por_id = usuario_id
    transaccion.confirmar()
    return pedido


def cobrar_pedido(id_pedido: int, cobro: DatosDeCobro, usuario_id: int) -> tuple[Pedido, Venta]:
    """Cobra un pedido: lo convierte en una venta de la caja abierta, todo en un paso.

    Libera lo que tenía reservado y la venta lo descuenta como cualquier venta (así el
    stock no se cuenta dos veces, y anular la venta después funciona como siempre).
    Lanza PedidoNoEncontrado, PedidoCerrado o un ErrorDeVenta (sin caja abierta, pagos
    que no suman...): en ese caso no cambia nada y el pedido sigue pendiente.
    """
    pedido = pedido_pendiente(id_pedido)
    datos = DatosDeVenta(
        medio_de_precios=cobro.medio_de_precios,
        items=items_del_pedido(pedido),
        pagado_efectivo=cobro.pagado_efectivo,
        pagado_transferencia=cobro.pagado_transferencia,
        pagado_credito=cobro.pagado_credito,
        descuento=cobro.descuento,
        cliente=pedido.cliente,
        nota=pedido.nota,
    )
    try:
        caja_para_vender()  # primero la caja (y avisa si no hay ninguna abierta)
        productos.bloquear(set(stock.reservado_por_el_pedido(pedido.id)))
        stock.liberar_pedido(pedido.id, usuario_id)
        venta = guardar_venta(datos, usuario_id)
    except ErrorDeVenta:
        transaccion.deshacer()
        raise
    pedido.cobrado_en = datetime.now(UTC)
    pedido.venta_id = venta.id
    transaccion.confirmar()
    return pedido, venta
