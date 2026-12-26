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
