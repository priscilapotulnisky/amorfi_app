/* Reglas de la pantalla de stock (puras: sin API ni pantalla, se prueban solas). */
import type { Categoria } from '@/servicios/catalogo'
import type { StockDeProducto } from '@/servicios/stock'

import { CATEGORIAS } from './carta'
import { paraBuscar } from './formato'

export type NivelDeStock = 'sin' | 'poco' | 'bien'

/** Hasta cuántas unidades se considera "poco": media docena, o 2 postres. */
const POCO: Partial<Record<Categoria, number>> = { postre: 2 }
const POCO_POR_DEFECTO = 6

export function nivelDeStock(categoria: Categoria, cantidad: number): NivelDeStock {
  if (cantidad <= 0) return 'sin'
  return cantidad <= (POCO[categoria] ?? POCO_POR_DEFECTO) ? 'poco' : 'bien'
}

export interface GrupoDeStock {
  categoria: Categoria
  nombre: string
  productos: StockDeProducto[]
}

/**
 * El stock agrupado por categoría (en el orden de la carta) y por nombre. Con búsqueda,
 * solo los que la tienen en el nombre (sin importar tildes, mayúsculas ni letras dobles).
 */
export function agruparStock(stock: StockDeProducto[], busqueda = ''): GrupoDeStock[] {
  const buscado = paraBuscar(busqueda)
  const encontrados = stock
    .filter((s) => paraBuscar(s.nombre).includes(buscado))
    .sort((a, b) => a.nombre.localeCompare(b.nombre, 'es'))

  return CATEGORIAS.map(({ categoria, nombre }) => ({
    categoria,
    nombre,
    productos: encontrados.filter((s) => s.categoria === categoria),
  })).filter((grupo) => grupo.productos.length > 0)
}
