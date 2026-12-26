/*
  Store del pedido (Pinia): lo que se está por vender. Vive en el almacén (y no en la
  pantalla) para que no se pierda si se va a otra pantalla y se vuelve.
*/
import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import type { MedioDePago } from '@/servicios/caja'
import type { Producto } from '@/servicios/catalogo'
import type { ItemPedido } from '@/servicios/ventas'
import { leerMonto } from '@/utilidades/productos'

/**
 * Una línea del pedido: un producto, un miti miti (mitad de una pizza y mitad de otra)
 * o un ítem libre (nombre y precio escritos a mano). "clave" la identifica: sumar lo
 * mismo otra vez aumenta la cantidad de esa línea en vez de repetirla.
 */
export type LineaDelPedido = { clave: string; cantidad: number } & (
  | { tipo: 'producto'; producto: Producto }
  | { tipo: 'miti_miti'; primera: Producto; segunda: Producto }
  | { tipo: 'libre'; nombre: string; precio: number }
)

/** Lo que se muestra de una línea. */
export function nombreDeLinea(linea: LineaDelPedido): string {
  if (linea.tipo === 'producto') return linea.producto.nombre
  if (linea.tipo === 'miti_miti')
    return `Miti miti: ${linea.primera.nombre} / ${linea.segunda.nombre}`
  return linea.nombre
}

/** El precio de un producto según cómo se cobra. */
export function precioSegunMedio(producto: Producto, medio: MedioDePago): number {
  return medio === 'efectivo' ? producto.precio_efectivo : producto.precio_transferencia
}

export const usePedido = defineStore('pedido', () => {
  const lineas = ref<LineaDelPedido[]>([])
  const medio = ref<MedioDePago>('efectivo')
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
        return { tipo: 'producto', producto_id: linea.producto.id, cantidad }
      if (linea.tipo === 'miti_miti')
        return {
          tipo: 'miti_miti',
          producto_id: linea.primera.id,
          segundo_producto_id: linea.segunda.id,
          cantidad,
        }
      return { tipo: 'libre', nombre: linea.nombre, precio: linea.precio, cantidad }
    }),
  )

  /** Cuántas unidades de ese producto hay en el pedido (para el stock; sin miti miti). */
  function unidadesDe(productoId: number): number {
    const linea = lineas.value.find((l) => l.tipo === 'producto' && l.producto.id === productoId)
    return linea?.cantidad ?? 0
  }

  /** Suma una unidad de la línea con esa clave, o agrega la línea nueva si no está. */
  function agregar(nueva: LineaDelPedido) {
    const linea = lineas.value.find((l) => l.clave === nueva.clave)
    if (linea) linea.cantidad++
    else lineas.value.push(nueva)
  }

  function sumar(producto: Producto) {
    agregar({ clave: `producto-${producto.id}`, cantidad: 1, tipo: 'producto', producto })
  }

  /** Muzzarella / Especial y Especial / Muzzarella son el mismo miti miti (misma línea). */
  function sumarMitiMiti(primera: Producto, segunda: Producto) {
    const [a, b] = primera.id < segunda.id ? [primera, segunda] : [segunda, primera]
    agregar({ clave: `miti-${a.id}-${b.id}`, cantidad: 1, tipo: 'miti_miti', primera, segunda })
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
