/* Reglas de la pantalla de stock (puras: sin API ni pantalla, se prueban solas). */
import type { Categoria } from '@/servicios/catalogo'
import type {
  ItemDeProduccion,
  ItemDeSalida,
  MotivoDeSalida,
  StockDeProducto,
} from '@/servicios/stock'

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

/** El mismo tope que pone la API por producto (ataja errores de tipeo). */
export const CANTIDAD_MAXIMA = 1000

export interface ProduccionLeida {
  items: ItemDeProduccion[]
  errores: Record<number, string> // por id de producto
}

/**
 * Lee lo que se escribió en cada campo de la producción ({id: texto}). Los vacíos no
 * cuentan; los demás tienen que ser un número entero entre 1 y CANTIDAD_MAXIMA.
 */
export function leerProduccion(escritas: Record<number, string>): ProduccionLeida {
  const items: ItemDeProduccion[] = []
  const errores: Record<number, string> = {}
  for (const [id, texto] of Object.entries(escritas)) {
    const limpio = texto.trim()
    if (!limpio) continue
    const cantidad = Number(limpio)
    if (/^\d+$/.test(limpio) && cantidad >= 1 && cantidad <= CANTIDAD_MAXIMA) {
      items.push({ producto_id: Number(id), cantidad })
    } else {
      errores[Number(id)] = `Un número entre 1 y ${CANTIDAD_MAXIMA}.`
    }
  }
  return { items, errores }
}

/** Cómo se muestra cada motivo de salida. */
export const TEXTO_DEL_MOTIVO: Record<MotivoDeSalida, string> = {
  regalo: 'Regalo',
  consumo_personal: 'Consumo del personal',
}

/** Los productos de una salida en una línea, ej.: "2 Carne, 1 Flan". */
export function describirItems(items: ItemDeSalida[]): string {
  return items.map((item) => `${item.cantidad} ${item.nombre}`).join(', ')
}
