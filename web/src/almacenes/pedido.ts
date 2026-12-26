/*
  Store del pedido (Pinia): lo que se está por vender. Vive en el almacén (y no en la
  pantalla) para que no se pierda si se va a otra pantalla y se vuelve.
*/
import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import type { MedioDePago } from '@/servicios/caja'
import type { Producto } from '@/servicios/catalogo'
import type { ItemPedido } from '@/servicios/ventas'

/** Una línea del pedido: un producto del catálogo y cuántas unidades. */
export interface LineaDelPedido {
  producto: Producto
  cantidad: number
}

/** El precio de un producto según cómo se cobra. */
export function precioSegunMedio(producto: Producto, medio: MedioDePago): number {
  return medio === 'efectivo' ? producto.precio_efectivo : producto.precio_transferencia
}

export const usePedido = defineStore('pedido', () => {
  const lineas = ref<LineaDelPedido[]>([])
  const medio = ref<MedioDePago>('efectivo')

  const vacio = computed(() => lineas.value.length === 0)

  /** Los ítems como los espera la API (en el orden en que se agregaron). */
  const itemsParaLaApi = computed<ItemPedido[]>(() =>
    lineas.value.map(({ producto, cantidad }) => ({
      tipo: 'producto',
      producto_id: producto.id,
      cantidad,
    })),
  )

  /** Cuántas unidades de ese producto hay en el pedido. */
  function unidadesDe(productoId: number): number {
    return lineas.value.find((l) => l.producto.id === productoId)?.cantidad ?? 0
  }

  /** Suma una unidad (si el producto ya está, aumenta su cantidad). */
  function sumar(producto: Producto) {
    const linea = lineas.value.find((l) => l.producto.id === producto.id)
    if (linea) linea.cantidad++
    else lineas.value.push({ producto, cantidad: 1 })
  }

  /** Resta una unidad (con la última, el producto sale del pedido). */
  function restar(productoId: number) {
    const linea = lineas.value.find((l) => l.producto.id === productoId)
    if (!linea) return
    if (linea.cantidad > 1) linea.cantidad--
    else quitar(productoId)
  }

  function quitar(productoId: number) {
    lineas.value = lineas.value.filter((l) => l.producto.id !== productoId)
  }

  function vaciar() {
    lineas.value = []
  }

  return { lineas, medio, vacio, itemsParaLaApi, unidadesDe, sumar, restar, quitar, vaciar }
})
