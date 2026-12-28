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

/** Por qué sale algo del stock sin venderse. */
export type MotivoDeSalida = 'regalo' | 'consumo_personal'

/** Un producto de una salida y cuántas unidades salieron. */
export interface ItemDeSalida {
  producto_id: number
  nombre: string
  categoria: Categoria
  cantidad: number
}

/** Lo que salió del stock sin venderse (un regalo, lo que comió el personal). */
export interface Salida {
  id: number
  creado_en: string
  usuario_id: number
  usuario: string // el nombre de quien la cargó
  motivo: MotivoDeSalida
  nota: string | null
  items: ItemDeSalida[]
  anulado: boolean
  anulado_en: string | null
  anulado_por_id: number | null
}

export interface DatosDeSalidaNueva {
  items: ItemDeProduccion[]
  motivo: MotivoDeSalida
  nota?: string
}

/** Las salidas de hoy (anuladas incluidas), en orden de llegada. */
export function listarSalidas(): Promise<Salida[]> {
  return api.obtener<Salida[]>('/salidas')
}

/** Resta del stock lo que sale sin venderse (todo junto). No toca la caja. */
export function cargarSalida(datos: DatosDeSalidaNueva): Promise<Salida> {
  return api.crear<Salida>('/salidas', datos)
}

/** Anula una salida (no se borra): el stock vuelve a sumar esas unidades. */
export function anularSalida(id: number): Promise<Salida> {
  return api.crear<Salida>(`/salidas/${id}/anular`)
}
