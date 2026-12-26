/* Pedidos de los resúmenes a la API (solo el administrador). */
import { api } from './api'
import type { Categoria } from './catalogo'
import type { FormaDePizza } from './ventas'

/** Cuánto se vendió de un producto (o de un ítem libre, juntado por nombre). */
export interface LineaDeResumen {
  producto_id: number | null // vacío en los ítems libres
  nombre: string
  categoria: Categoria | null // vacía en los ítems libres
  forma: FormaDePizza | null // piedra o molde, en las pizzas (vacía en las ventas de antes)
  unidades: number // puede terminar en ,5 por el miti miti
  importe: number
}

/** Lo vendido de cada producto entre dos días de Argentina ("AAAA-MM-DD", incluidos), de más a menos. */
export function resumenPorProducto(desde: string, hasta: string): Promise<LineaDeResumen[]> {
  return api.obtener<LineaDeResumen[]>(`/resumen/productos?desde=${desde}&hasta=${hasta}`)
}
