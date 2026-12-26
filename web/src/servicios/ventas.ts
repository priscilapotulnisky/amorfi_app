/* Pedidos de las ventas a la API. */
import { api } from './api'
import type { MedioDePago } from './caja'

/** Un ítem del pedido, como lo espera la API. */
export type ItemPedido =
  | { tipo: 'producto'; producto_id: number; cantidad: number }
  | { tipo: 'miti_miti'; producto_id: number; segundo_producto_id: number; cantidad: number }
  | { tipo: 'libre'; nombre: string; precio: number; cantidad: number }

export interface ItemCotizado {
  tipo: ItemPedido['tipo']
  producto_id: number | null
  segundo_producto_id: number | null
  nombre: string
  cantidad: number
  precio_unitario: number
  subtotal: number
}

export interface PromoAplicada {
  promo_id: number
  nombre: string
  veces: number
  ahorro: number
}

/** Cuánto sale un pedido, con las promos y el descuento manual ya aplicados. */
export interface Cotizacion {
  medio_de_precios: MedioDePago
  subtotal: number
  descuento_promos: number
  descuento: number
  total: number
  items: ItemCotizado[]
  promos_aplicadas: PromoAplicada[]
}

/** Cuánto sale el pedido, sin guardar nada (para saber cuánto cobrar). */
export function cotizarVenta(
  medio_de_precios: MedioDePago,
  items: ItemPedido[],
  descuento = 0,
): Promise<Cotizacion> {
  return api.crear<Cotizacion>('/ventas/cotizar', { medio_de_precios, items, descuento })
}
