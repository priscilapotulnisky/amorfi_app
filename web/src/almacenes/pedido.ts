/*
  Store del pedido (Pinia): lo que se está por vender. Vive en el almacén (y no en la
  pantalla) para que no se pierda si se va a otra pantalla y se vuelve.
*/
import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import type { Producto } from '@/servicios/catalogo'
import type { FormaDePizza, ItemPedido, MedioDePrecios } from '@/servicios/ventas'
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

/** El precio de un producto según cómo se cobra (con crédito: transferencia + 10%). */
export function precioSegunMedio(producto: Producto, medio: MedioDePrecios): number {
  if (medio === 'efectivo') return producto.precio_efectivo
  if (medio === 'credito') return conRecargoDeCredito(producto.precio_transferencia)
  return producto.precio_transferencia
}

export const usePedido = defineStore('pedido', () => {
  const lineas = ref<LineaDelPedido[]>([])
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
    const clave = forma ? `producto-${producto.id}-${forma}` : `producto-${producto.id}`
    agregar({ clave, cantidad: 1, tipo: 'producto', producto, forma })
  }

  /** Muzzarella / Especial y Especial / Muzzarella son el mismo miti miti (misma línea). */
  function sumarMitiMiti(primera: Producto, segunda: Producto, forma: FormaDePizza) {
    const [a, b] = primera.id < segunda.id ? [primera, segunda] : [segunda, primera]
    const clave = `miti-${a.id}-${b.id}-${forma}`
    agregar({ clave, cantidad: 1, tipo: 'miti_miti', primera, segunda, forma })
  }

  /** Mismo nombre (sin importar mayúsculas) y mismo precio: misma línea. */
  function sumarLibre(nombre: string, precio: number) {
    const clave = `libre-${nombre.trim().toLowerCase()}-${precio}`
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
  }

  return {
    lineas,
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
  }
})
