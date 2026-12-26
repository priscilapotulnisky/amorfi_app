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

/** Lo necesario para registrar una venta. */
export interface DatosDeVenta {
  medio_de_precios: MedioDePago
  items: ItemPedido[]
  pagado_efectivo: number
  pagado_transferencia: number // las dos partes suman el total
  descuento: number
  cliente: string | null
  nota: string | null
}

export interface ItemVendido extends ItemCotizado {
  id: number
}

/** Una venta registrada, con lo que se cobró de cada cosa. */
export interface Venta {
  id: number
  creada_en: string
  usuario_id: number
  caja_id: number
  medio_de_precios: MedioDePago
  subtotal: number
  descuento_promos: number
  descuento: number
  total: number
  pagado_efectivo: number
  pagado_transferencia: number
  cliente: string | null
  nota: string | null
  anulada: boolean
  anulada_en: string | null
  anulada_por_id: number | null
  items: ItemVendido[]
  promos_aplicadas: PromoAplicada[]
}

/** Registra la venta (y descuenta el stock). */
export function registrarVenta(datos: DatosDeVenta): Promise<Venta> {
  return api.crear<Venta>('/ventas', datos)
}

/** Una página de resultados, como las devuelve la API. */
export interface Pagina<T> {
  resultados: T[]
  total: number // cuántos hay en total (en todas las páginas)
  pagina: number
  por_pagina: number
}

export interface FiltrosDeVentas {
  desde?: string // día de Argentina, "AAAA-MM-DD" (incluido)
  hasta?: string // ídem (incluido)
  pagina?: number
  por_pagina?: number
}

/** Las ventas (también las anuladas), de la más nueva a la más vieja, de a páginas. */
export function listarVentas(filtros: FiltrosDeVentas = {}): Promise<Pagina<Venta>> {
  const parametros = new URLSearchParams()
  for (const [clave, valor] of Object.entries(filtros)) {
    if (valor !== undefined) parametros.set(clave, String(valor))
  }
  const consulta = parametros.toString()
  return api.obtener<Pagina<Venta>>(`/ventas${consulta ? `?${consulta}` : ''}`)
}

/** Anula una venta: deja de contar en la caja y su stock vuelve. Solo si su caja sigue abierta. */
export function anularVenta(id: number): Promise<Venta> {
  return api.crear<Venta>(`/ventas/${id}/anular`)
}
