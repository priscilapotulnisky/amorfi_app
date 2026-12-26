/* Pedidos del stock a la API. */
import { api } from './api'
import type { Categoria } from './catalogo'

/** Cuánto hay de un producto que lleva stock (empanadas, fatay y postres). */
export interface StockDeProducto {
  producto_id: number
  nombre: string
  categoria: Categoria
  cantidad: number
}

export function consultarStock(): Promise<StockDeProducto[]> {
  return api.obtener<StockDeProducto[]>('/stock')
}

/** Cuántas unidades de un producto se cocinaron. */
export interface ItemDeProduccion {
  producto_id: number
  cantidad: number
}

/** Suma al stock lo que se cocinó (todo junto). Devuelve el stock actualizado. */
export function cargarProduccion(items: ItemDeProduccion[]): Promise<StockDeProducto[]> {
  return api.crear<StockDeProducto[]>('/produccion', { items })
}
