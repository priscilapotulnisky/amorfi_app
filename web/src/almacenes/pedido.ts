/*
  Store del pedido (Pinia): lo que se está por vender. Vive en el almacén (y no en la
  pantalla) para que no se pierda si se va a otra pantalla y se vuelve.
*/
import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import type { Producto } from '@/servicios/catalogo'
import type { Pedido } from '@/servicios/pedidos'
import type { FormaDePizza, ItemPedido, MedioDePrecios, Venta } from '@/servicios/ventas'
import { nombreConForma } from '@/utilidades/carta'
import { leerMonto } from '@/utilidades/productos'

/**
 * Una línea del pedido: un producto, un miti miti (mitad de una pizza y mitad de otra)
 * o un ítem libre (nombre y precio escritos a mano). "clave" la identifica: sumar lo
 * mismo otra vez aumenta la cantidad de esa línea en vez de repetirla.
 * Las pizzas llevan su forma (piedra o molde): la misma pizza de cada forma son dos líneas.
 */
export type LineaDelPedido = { clave: string; cantidad: number } & (
  | { tipo: 'producto'; producto: Producto; forma: FormaDePizza | null }
  | { tipo: 'miti_miti'; primera: Producto; segunda: Producto; forma: FormaDePizza }
  | { tipo: 'libre'; nombre: string; precio: number }
)

/** Lo que se muestra de una línea (con la forma, si es una pizza: "Muzzarella · Piedra"). */
export function nombreDeLinea(linea: LineaDelPedido): string {
  if (linea.tipo === 'libre') return linea.nombre
  const nombre =
    linea.tipo === 'producto'
      ? linea.producto.nombre
      : `Miti miti: ${linea.primera.nombre} / ${linea.segunda.nombre}`
  return nombreConForma(nombre, linea.forma)
}

/**
 * El precio de transferencia + el 10% del crédito, redondeado al peso (la misma cuenta
 * que hace la API). Ej.: $8500 -> $9350.
 */
export function conRecargoDeCredito(precio: number): number {
  return Math.floor((precio * 110 + 50) / 100)
}

/**
 * La cuenta al revés: el precio sin el 10% del crédito (para volver a cargar un ítem libre
 * de una venta con crédito sin sumarle el recargo dos veces). Ej.: $550 -> $500.
 */
export function sinRecargoDeCredito(precio: number): number {
  const aproximado = Math.round((precio * 100) / 110)
  const exacto = [aproximado, aproximado - 1, aproximado + 1].find(
    (base) => conRecargoDeCredito(base) === precio,
  )
  return exacto ?? aproximado
}

/** Un ítem guardado (de un pedido por cobrar o de una venta), para volver a ponerlo en pantalla. */
interface ItemGuardado {
  tipo: ItemPedido['tipo']
  producto_id: number | null
  segundo_producto_id: number | null
  nombre: string | null // solo el ítem libre
  precio: number | null // ídem
  forma: FormaDePizza | null
  cantidad: number
}

/** El precio de un producto según cómo se cobra (con crédito: transferencia + 10%). */
export function precioSegunMedio(producto: Producto, medio: MedioDePrecios): number {
  if (medio === 'efectivo') return producto.precio_efectivo
  if (medio === 'credito') return conRecargoDeCredito(producto.precio_transferencia)
  return producto.precio_transferencia
}

// Las claves de las líneas: lo mismo sumado dos veces cae en la misma línea.
function claveDeProducto(producto: Producto, forma: FormaDePizza | null): string {
  return forma ? `producto-${producto.id}-${forma}` : `producto-${producto.id}`
}

/** Muzzarella / Especial y Especial / Muzzarella son el mismo miti miti (misma clave). */
function claveDeMitiMiti(primera: Producto, segunda: Producto, forma: FormaDePizza): string {
  const [menor, mayor] = [primera.id, segunda.id].sort((x, y) => x - y)
  return `miti-${menor}-${mayor}-${forma}`
}

function claveDeLibre(nombre: string, precio: number): string {
  return `libre-${nombre.trim().toLowerCase()}-${precio}`
}

export const usePedido = defineStore('pedido', () => {
  const lineas = ref<LineaDelPedido[]>([])
  // El número del pedido por cobrar que está en pantalla (null: es uno nuevo).
  const pedidoGuardado = ref<number | null>(null)
  // Una venta recién anulada para corregirla: Vender la pone en pantalla al tener la carta.
  const ventaACorregir = ref<Venta | null>(null)
  const medio = ref<MedioDePrecios>('efectivo')
  // Lo que se escribió en el descuento, el cliente y la nota (todo opcional).
  const descuentoEscrito = ref('')
  const cliente = ref('')
  const nota = ref('')

  const vacio = computed(() => lineas.value.length === 0)

  /** El descuento en pesos (0 si no hay), o null si lo escrito no es un monto. */
  const descuento = computed(() =>
    descuentoEscrito.value.trim() ? leerMonto(descuentoEscrito.value) : 0,
  )

  /** Los ítems como los espera la API (en el orden en que se agregaron). */
  const itemsParaLaApi = computed<ItemPedido[]>(() =>
    lineas.value.map((linea): ItemPedido => {
      const { cantidad } = linea
      if (linea.tipo === 'producto')
        return {
          tipo: 'producto',
          producto_id: linea.producto.id,
          cantidad,
          ...(linea.forma && { forma: linea.forma }),
        }
      if (linea.tipo === 'miti_miti')
        return {
          tipo: 'miti_miti',
          producto_id: linea.primera.id,
          segundo_producto_id: linea.segunda.id,
          cantidad,
          forma: linea.forma,
        }
      return { tipo: 'libre', nombre: linea.nombre, precio: linea.precio, cantidad }
    }),
  )

  /**
   * Cuántas unidades de ese producto hay en el pedido (sin miti miti). Con forma, solo
   * las de esa forma; sin ella, todas.
   */
  function unidadesDe(productoId: number, forma?: FormaDePizza): number {
    return lineas.value.reduce(
      (total, l) =>
        l.tipo === 'producto' && l.producto.id === productoId && (!forma || l.forma === forma)
          ? total + l.cantidad
          : total,
      0,
    )
  }

  /** Suma una unidad de la línea con esa clave, o agrega la línea nueva si no está. */
  function agregar(nueva: LineaDelPedido) {
    const linea = lineas.value.find((l) => l.clave === nueva.clave)
    if (linea) linea.cantidad++
    else lineas.value.push(nueva)
  }

  /** Suma un producto; si es una pizza, con su forma (piedra o molde). */
  function sumar(producto: Producto, forma: FormaDePizza | null = null) {
    agregar({
      clave: claveDeProducto(producto, forma),
      cantidad: 1,
      tipo: 'producto',
      producto,
      forma,
    })
  }

  /** Muzzarella / Especial y Especial / Muzzarella son el mismo miti miti (misma línea). */
  function sumarMitiMiti(primera: Producto, segunda: Producto, forma: FormaDePizza) {
    const clave = claveDeMitiMiti(primera, segunda, forma)
    agregar({ clave, cantidad: 1, tipo: 'miti_miti', primera, segunda, forma })
  }

  /** Mismo nombre (sin importar mayúsculas) y mismo precio: misma línea. */
  function sumarLibre(nombre: string, precio: number) {
    const clave = claveDeLibre(nombre, precio)
    agregar({ clave, cantidad: 1, tipo: 'libre', nombre: nombre.trim(), precio })
  }

  /** Suma una unidad a una línea que ya está. */
  function sumarUno(clave: string) {
    const linea = lineas.value.find((l) => l.clave === clave)
    if (linea) linea.cantidad++
  }

  /** Resta una unidad (con la última, la línea sale del pedido). */
  function restar(clave: string) {
    const linea = lineas.value.find((l) => l.clave === clave)
    if (!linea) return
    if (linea.cantidad > 1) linea.cantidad--
    else quitar(clave)
  }

  function quitar(clave: string) {
    lineas.value = lineas.value.filter((l) => l.clave !== clave)
  }

  function vaciar() {
    lineas.value = []
  }

  /** Deja todo listo para la venta siguiente (el medio queda como estaba). */
  function reiniciar() {
    vaciar()
    descuentoEscrito.value = ''
    cliente.value = ''
    nota.value = ''
    pedidoGuardado.value = null
  }

  /**
   * Las líneas de unos ítems guardados. Los productos se buscan en la carta: los que no
   * están (se desactivaron) quedan afuera y se cuentan en "faltan".
   */
  function lineasDe(items: ItemGuardado[], carta: Producto[]) {
    const porId = new Map(carta.map((p) => [p.id, p]))
    const cargadas: LineaDelPedido[] = []
    let faltan = 0
    for (const item of items) {
      const { cantidad, forma } = item
      const producto = item.producto_id === null ? undefined : porId.get(item.producto_id)
      if (item.tipo === 'libre' && item.nombre !== null && item.precio !== null) {
        const clave = claveDeLibre(item.nombre, item.precio)
        cargadas.push({ clave, cantidad, tipo: 'libre', nombre: item.nombre, precio: item.precio })
      } else if (item.tipo === 'producto' && producto) {
        cargadas.push({
          clave: claveDeProducto(producto, forma),
          cantidad,
          tipo: 'producto',
          producto,
          forma,
        })
      } else if (item.tipo === 'miti_miti' && producto && forma) {
        const segunda = porId.get(item.segundo_producto_id ?? -1)
        if (!segunda) faltan++
        else
          cargadas.push({
            clave: claveDeMitiMiti(producto, segunda, forma),
            cantidad,
            tipo: 'miti_miti',
            primera: producto,
            segunda,
            forma,
          })
      } else faltan++
    }
    return { cargadas, faltan }
  }

  /**
   * Pone en pantalla un pedido por cobrar (lo que hubiera se reemplaza), para seguir
   * agregando cosas o cobrarlo. Devuelve cuántos ítems quedaron afuera (ver lineasDe).
   */
  function cargarPedido(pedido: Pedido, carta: Producto[]): number {
    const { cargadas, faltan } = lineasDe(pedido.items, carta)
    reiniciar()
    lineas.value = cargadas
    cliente.value = pedido.cliente ?? ''
    nota.value = pedido.nota ?? ''
    pedidoGuardado.value = pedido.id
    return faltan
  }

  /**
   * Pone en pantalla una venta (ya anulada) para corregirla y cobrarla de nuevo: sus ítems,
   * el medio, el descuento, el cliente y la nota. Devuelve cuántos ítems quedaron afuera.
   */
  function cargarVenta(venta: Venta, carta: Producto[]): number {
    const conCredito = venta.medio_de_precios === 'credito'
    const items = venta.items.map((item) => {
      const libre = item.tipo === 'libre'
      const precio = conCredito ? sinRecargoDeCredito(item.precio_unitario) : item.precio_unitario
      return { ...item, nombre: libre ? item.nombre : null, precio: libre ? precio : null }
    })
    const { cargadas, faltan } = lineasDe(items, carta)
    reiniciar()
    lineas.value = cargadas
    medio.value = venta.medio_de_precios
    descuentoEscrito.value = venta.descuento ? String(venta.descuento) : ''
    cliente.value = venta.cliente ?? ''
    nota.value = venta.nota ?? ''
    return faltan
  }

  return {
    lineas,
    pedidoGuardado,
    ventaACorregir,
    medio,
    descuentoEscrito,
    cliente,
    nota,
    vacio,
    descuento,
    itemsParaLaApi,
    unidadesDe,
    sumar,
    sumarMitiMiti,
    sumarLibre,
    sumarUno,
    restar,
    quitar,
    vaciar,
    reiniciar,
    cargarPedido,
    cargarVenta,
  }
})
