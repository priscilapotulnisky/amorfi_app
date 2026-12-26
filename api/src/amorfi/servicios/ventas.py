"""Casos de uso de las ventas: cotizarlas, registrarlas, consultarlas y anularlas."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime

from amorfi.modelos import (
    Caja,
    Categoria,
    ComponenteDePromo,
    FormaDePizza,
    ItemDeVenta,
    MedioDePrecios,
    Producto,
    PromoAplicada,
    TipoDeItem,
    Venta,
)
from amorfi.repositorios import cajas, productos, promos, transaccion, ventas
from amorfi.servicios import stock
from amorfi.servicios.precios import (
    ErrorDeVenta,
    calcular_total,
    con_recargo_de_credito,
    controlar_pagos,
    precio_miti_miti,
    precio_segun_medio,
)
from amorfi.servicios.promos import Clave, PromoDisponible, ResultadoDePromos, mejor_combinacion

# --- Lo que llega para registrar una venta ---


@dataclass(frozen=True)
class ItemDeProducto:
    """Un producto del catálogo. Si es una pizza, con su forma (piedra o molde)."""

    producto_id: int
    cantidad: int = 1
    forma: FormaDePizza | None = None


@dataclass(frozen=True)
class ItemMitiMiti:
    """Mitad de una pizza y mitad de otra, con su forma (la de la pizza entera)."""

    producto_id: int
    segundo_producto_id: int
    cantidad: int = 1
    forma: FormaDePizza | None = None


@dataclass(frozen=True)
class ItemLibre:
    """Algo que no está en el catálogo, con nombre y precio escritos a mano."""

    nombre: str
    precio: int
    cantidad: int = 1


type ItemPedido = ItemDeProducto | ItemMitiMiti | ItemLibre


@dataclass(frozen=True)
class DatosDeVenta:
    medio_de_precios: MedioDePrecios
    items: Sequence[ItemPedido]
    pagado_efectivo: int
    pagado_transferencia: int
    descuento: int = 0
    pagado_credito: int = 0
    cliente: str | None = None
    nota: str | None = None


# --- Errores (todos heredan de ErrorDeVenta, con su código para el front) ---


class VentaSinItems(ErrorDeVenta):
    codigo = "venta_sin_items"

    def __init__(self) -> None:
        super().__init__("La venta tiene que tener al menos un ítem.")


class ProductoNoDisponible(ErrorDeVenta):
    codigo = "producto_no_disponible"

    def __init__(self, producto_id: int) -> None:
        super().__init__(f"El producto {producto_id} no existe o está desactivado.")
        self.producto_id = producto_id


class MitiMitiInvalido(ErrorDeVenta):
    codigo = "miti_miti_invalido"

    def __init__(self) -> None:
        super().__init__("El miti miti es solo de pizzas.")


class ItemInvalido(ErrorDeVenta):
    codigo = "item_invalido"


class SinCajaAbierta(ErrorDeVenta):
    codigo = "no_hay_caja_abierta"

    def __init__(self) -> None:
        super().__init__("No hay ninguna caja abierta: hay que abrirla antes de vender.")


class VentaNoEncontrada(Exception):
    def __init__(self) -> None:
        super().__init__("No existe esa venta.")


class VentaYaAnulada(Exception):
    def __init__(self) -> None:
        super().__init__("Esa venta ya estaba anulada.")


class VentaDeCajaCerrada(Exception):
    def __init__(self) -> None:
        super().__init__("La caja de esa venta ya se cerró: no se puede anular.")


# --- Registrar ---


def texto_opcional(texto: str | None) -> str | None:
    """Sin espacios en los bordes; si queda vacío, None."""
    return (texto or "").strip() or None


def armar_item(
    pedido: ItemPedido, disponibles: dict[int, Producto], medio: MedioDePrecios
) -> ItemDeVenta:
    """Arma un ítem con el nombre y el precio de este momento.

    Con crédito, todo sale el precio de transferencia + 10%: también el miti miti (que se
    calcula como por transferencia y después lleva el recargo) y el ítem libre.
    """
    credito = medio is MedioDePrecios.CREDITO
    # El miti miti y el ítem libre se calculan con el precio base y el recargo va al final.
    medio_base = MedioDePrecios.TRANSFERENCIA if credito else medio
    if pedido.cantidad <= 0:
        raise ItemInvalido("La cantidad tiene que ser mayor que cero.")

    def disponible(producto_id: int) -> Producto:
        producto = disponibles.get(producto_id)
        if producto is None or not producto.activo:
            raise ProductoNoDisponible(producto_id)
        return producto

    def precio(producto: Producto) -> int:
        return precio_segun_medio(
            producto.precio_efectivo, producto.precio_transferencia, medio_base
        )

    def controlar_forma(es_pizza: bool, forma: FormaDePizza | None) -> None:
        """Las pizzas tienen que decir si son a la piedra o al molde; lo demás, no."""
        if es_pizza and forma is None:
            raise ItemInvalido("Falta elegir si la pizza es a la piedra o al molde.")
        if not es_pizza and forma is not None:
            raise ItemInvalido("Solo las pizzas son a la piedra o al molde.")

    # Vacíos en un ítem libre; el segundo, solo en un miti miti.
    producto_id: int | None
    segundo_id: int | None
    forma: FormaDePizza | None = None

    match pedido:
        case ItemDeProducto():
            producto = disponible(pedido.producto_id)
            controlar_forma(producto.categoria is Categoria.PIZZA, pedido.forma)
            forma = pedido.forma
            tipo, nombre, precio_unitario = TipoDeItem.PRODUCTO, producto.nombre, precio(producto)
            producto_id, segundo_id = producto.id, None

        case ItemMitiMiti():
            primera = disponible(pedido.producto_id)
            segunda = disponible(pedido.segundo_producto_id)
            if primera.categoria is not Categoria.PIZZA or segunda.categoria is not Categoria.PIZZA:
                raise MitiMitiInvalido()
            controlar_forma(True, pedido.forma)
            forma = pedido.forma
            tipo = TipoDeItem.MITI_MITI
            nombre = f"Miti miti: {primera.nombre} / {segunda.nombre}"
            precio_unitario = precio_miti_miti(precio(primera), precio(segunda))
            producto_id, segundo_id = primera.id, segunda.id

        case ItemLibre():
            nombre_libre = texto_opcional(pedido.nombre)
            if nombre_libre is None:
                raise ItemInvalido("El ítem libre necesita un nombre.")
            if pedido.precio <= 0:
                raise ItemInvalido("El precio del ítem libre tiene que ser mayor que cero.")
            tipo, nombre, precio_unitario = TipoDeItem.LIBRE, nombre_libre, pedido.precio
            producto_id, segundo_id = None, None

    if credito:
        precio_unitario = con_recargo_de_credito(precio_unitario)

    return ItemDeVenta(
        tipo=tipo,
        producto_id=producto_id,
        segundo_producto_id=segundo_id,
        nombre=nombre,
        forma=forma,
        cantidad=pedido.cantidad,
        precio_unitario=precio_unitario,
        subtotal=precio_unitario * pedido.cantidad,
    )


def ids_de_productos(items: Sequence[ItemPedido]) -> set[int]:
    """Los ids de todos los productos que nombra la venta, para buscarlos de una vez."""
    ids: set[int] = set()
    for item in items:
        if isinstance(item, ItemDeProducto):
            ids.add(item.producto_id)
        elif isinstance(item, ItemMitiMiti):
            ids.update((item.producto_id, item.segundo_producto_id))
    return ids


def clave_de_componente(componente: ComponenteDePromo) -> Clave:
    """La clave de un componente: el id del producto, o el nombre de su categoría."""
    if componente.producto_id is not None:
        return componente.producto_id
    if componente.categoria is not None:
        return componente.categoria.value
    # La base no lo permite (regla "producto_o_categoria"); si pasara, es un error grave.
    raise ValueError(f"El componente {componente.id} no tiene producto ni categoría.")


def promos_disponibles(medio: MedioDePrecios) -> list[PromoDisponible]:
    """Las promos activas, con el precio del medio de la venta (con crédito, el de
    transferencia + 10%).

    Las que no tienen precio para ese medio (la docena, por transferencia o con crédito)
    no entran.
    """
    disponibles = []
    for promo in promos.listar(solo_activas=True):
        if medio is MedioDePrecios.EFECTIVO:
            precio = promo.precio_efectivo
        elif promo.precio_transferencia is None:
            precio = None
        elif medio is MedioDePrecios.CREDITO:
            precio = con_recargo_de_credito(promo.precio_transferencia)
        else:
            precio = promo.precio_transferencia
        if precio is None:
            continue
        componentes: dict[Clave, int] = {}
        for componente in promo.componentes:
            clave = clave_de_componente(componente)
            componentes[clave] = componentes.get(clave, 0) + componente.cantidad
        disponibles.append(PromoDisponible(promo.id, promo.nombre, componentes, precio))
    return disponibles


def calcular_promos(
    items: Sequence[ItemDeVenta],
    disponibles: dict[int, Producto],
    promos_del_medio: Sequence[PromoDisponible],
) -> ResultadoDePromos:
    """Arma el pedido para el cálculo de promos y busca la mejor combinación.

    Solo entran los ítems de producto (el miti miti y los ítems libres no). Si alguna
    promo acepta cualquier producto de una categoría (ej.: empanadas comunes), esos
    productos cuentan juntos, por categoría; los demás, cada uno por su id.
    """
    categorias_agrupadas = {
        clave for promo in promos_del_medio for clave in promo.componentes if isinstance(clave, str)
    }
    pedido: dict[Clave, list[int]] = {}
    for item in items:
        if item.tipo is not TipoDeItem.PRODUCTO or item.producto_id is None:
            continue
        producto = disponibles[item.producto_id]
        clave: Clave = (
            producto.categoria.value
            if producto.categoria.value in categorias_agrupadas
            else producto.id
        )
        pedido.setdefault(clave, []).extend([item.precio_unitario] * item.cantidad)
    return mejor_combinacion(pedido, promos_del_medio)


def caja_para_vender() -> Caja:
    """La caja abierta, bloqueada hasta guardar la venta (así no se cierra en el medio).

    Lanza SinCajaAbierta si no hay ninguna.
    """
    caja = cajas.buscar_abierta(bloquear=True)
    if caja is None:
        raise SinCajaAbierta()
    return caja


@dataclass(frozen=True)
class Cotizacion:
    """Cuánto sale un pedido, con las promos y el descuento manual ya aplicados."""

    items: list[ItemDeVenta]
    subtotal: int
    promos: ResultadoDePromos
    descuento: int
    total: int


def armar_cotizacion(
    medio: MedioDePrecios, pedido: Sequence[ItemPedido], descuento: int
) -> tuple[Cotizacion, dict[int, Producto]]:
    """Calcula el pedido con los precios de este momento.

    Devuelve también los productos que nombra (la venta los necesita para el stock).
    Lanza un ErrorDeVenta si algo no está bien (producto desactivado, descuento mayor
    que lo que queda, etc.).
    """
    if not pedido:
        raise VentaSinItems()

    disponibles = productos.buscar_varios_por_id(ids_de_productos(pedido))
    items = [armar_item(item, disponibles, medio) for item in pedido]

    subtotal = sum(item.subtotal for item in items)
    # Primero las promos (la combinación más barata) y después el descuento manual.
    resultado = calcular_promos(items, disponibles, promos_disponibles(medio))
    total = calcular_total(subtotal - resultado.descuento, descuento)
    return Cotizacion(items, subtotal, resultado, descuento, total), disponibles


def cotizar(medio: MedioDePrecios, pedido: Sequence[ItemPedido], descuento: int = 0) -> Cotizacion:
    """Cuánto sale un pedido, sin guardar nada: para saber cuánto cobrar antes de vender.

    Usa el mismo cálculo que registrar_venta, así el total es siempre el mismo.
    No controla el stock ni la caja: eso se controla al registrar la venta.
    """
    cotizacion, _ = armar_cotizacion(medio, pedido, descuento)
    return cotizacion


def registrar_venta(datos: DatosDeVenta, usuario_id: int) -> Venta:
    """Arma la venta con los precios de este momento, la controla y la guarda.

    (Ver guardar_venta: esto es lo mismo, y además confirma.)
    """
    venta = guardar_venta(datos, usuario_id)
    transaccion.confirmar()
    return venta


def guardar_venta(datos: DatosDeVenta, usuario_id: int) -> Venta:
    """Arma la venta con los precios de este momento, la controla y la deja lista para
    guardar, sin confirmar (así el cobro de un pedido la hace junto con sus otros cambios).

    Lanza un ErrorDeVenta (con un mensaje claro) si algo no está bien: un producto que
    no existe o está desactivado, un miti miti que no es de pizzas, un descuento mayor
    que el subtotal, pagos que no suman el total, no hay caja abierta...
    En ese caso no se guarda nada. Si todo está bien, la venta queda en la caja abierta
    y se descuenta el stock de lo vendido (si no alcanzaba, lo que faltaba se anota como
    producción hecha en el momento).
    """
    # Primero, sin bloquear, para avisar enseguida si no hay caja.
    if cajas.buscar_abierta() is None:
        raise SinCajaAbierta()

    cotizacion, disponibles = armar_cotizacion(datos.medio_de_precios, datos.items, datos.descuento)
    controlar_pagos(
        cotizacion.total,
        datos.medio_de_precios,
        datos.pagado_efectivo,
        datos.pagado_transferencia,
        datos.pagado_credito,
    )

    # La caja y el stock se bloquean al final, justo antes de guardar: así los bloqueos
    # duran lo menos posible. Siempre en el mismo orden: primero la caja, después los
    # productos (para que dos operaciones no queden esperándose entre sí).
    caja = caja_para_vender()
    unidades = stock.unidades_que_llevan_stock(cotizacion.items, disponibles)
    stock.reservar(unidades, usuario_id)

    venta = Venta(
        usuario_id=usuario_id,
        caja_id=caja.id,
        medio_de_precios=datos.medio_de_precios,
        subtotal=cotizacion.subtotal,
        descuento_promos=cotizacion.promos.descuento,
        descuento=datos.descuento,
        total=cotizacion.total,
        pagado_efectivo=datos.pagado_efectivo,
        pagado_transferencia=datos.pagado_transferencia,
        pagado_credito=datos.pagado_credito,
        cliente=texto_opcional(datos.cliente),
        nota=texto_opcional(datos.nota),
        items=cotizacion.items,
        promos_aplicadas=[
            PromoAplicada(promo_id=p.id, nombre=p.nombre, veces=p.veces, ahorro=p.ahorro)
            for p in cotizacion.promos.aplicadas
        ],
    )
    ventas.agregar(venta)
    stock.descontar_venta(venta.id, unidades, usuario_id)
    return venta


def consultar_venta(id_venta: int) -> Venta:
    """La venta con sus ítems. Lanza VentaNoEncontrada si no existe."""
    venta = ventas.buscar_por_id(id_venta)
    if venta is None:
        raise VentaNoEncontrada()
    return venta


def anular_venta(id_venta: int, usuario_id: int) -> Venta:
    """Marca la venta como anulada, con quién y cuándo, y devuelve su stock.

    No se borra nada. Una venta anulada no cuenta en la caja.
    Lanza VentaYaAnulada si ya lo estaba, y VentaDeCajaCerrada si su caja ya se cerró
    (el cierre ya no cambia).
    """
    venta = consultar_venta(id_venta)
    if venta.anulada:
        raise VentaYaAnulada()
    abierta = cajas.buscar_abierta(bloquear=True)
    if abierta is None or abierta.id != venta.caja_id:
        raise VentaDeCajaCerrada()

    venta.anulada_en = datetime.now(UTC)
    venta.anulada_por_id = usuario_id
    stock.devolver_venta(venta.id, usuario_id)
    transaccion.confirmar()
    return venta
