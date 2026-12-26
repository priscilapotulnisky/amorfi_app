/* Reglas de la pantalla de la carta (puras: sin API ni pantalla, se prueban solas). */
import type { Categoria, Producto, Promo } from '@/servicios/catalogo'
import type { FormaDePizza } from '@/servicios/ventas'

import { paraBuscar } from './formato'

/** Las categorías en el orden de la carta, con su nombre para mostrar. */
export const CATEGORIAS: { categoria: Categoria; nombre: string }[] = [
  { categoria: 'pizza', nombre: 'Pizzas' },
  { categoria: 'empanada_comun', nombre: 'Empanadas comunes' },
  { categoria: 'empanada_especial', nombre: 'Empanadas especiales' },
  { categoria: 'fatay', nombre: 'Fatay' },
  { categoria: 'postre', nombre: 'Postres' },
  { categoria: 'otro', nombre: 'Otros' },
]

/**
 * Las categorías donde todos los productos valen lo mismo: a esas se les cambia el precio
 * de una vez. Las pizzas no (cada una tiene su precio), ni "otros" (bebidas y demás).
 */
export const CATEGORIAS_CON_PRECIO_COMUN: Categoria[] = [
  'empanada_comun',
  'empanada_especial',
  'postre',
]

/** Las formas de una pizza, en el orden en que se muestran, con su texto. */
export const FORMAS: { forma: FormaDePizza; texto: string }[] = [
  { forma: 'piedra', texto: 'Piedra' },
  { forma: 'molde', texto: 'Molde' },
]

/** "Piedra" o "Molde" (vacío si no tiene: lo que no es pizza o una venta de antes). */
export function textoDeForma(forma: FormaDePizza | null | undefined): string {
  return FORMAS.find((f) => f.forma === forma)?.texto ?? ''
}

/** El nombre con la forma, si la tiene: "Muzzarella · Piedra" (o solo "Muzzarella"). */
export function nombreConForma(nombre: string, forma: FormaDePizza | null | undefined): string {
  return forma ? `${nombre} · ${textoDeForma(forma)}` : nombre
}

export interface GrupoDeProductos {
  categoria: Categoria
  nombre: string
  productos: Producto[]
}

/**
 * Qué tan bien coincide algo con la búsqueda (menor = mejor), o null si no coincide:
 * 0 si el nombre empieza con lo buscado, 1 si lo tiene en otra parte del nombre,
 * 2 si solo está en la descripción.
 */
function relevancia(buscado: string, nombre: string, descripcion: string | null): number | null {
  const enElNombre = paraBuscar(nombre)
  if (enElNombre.startsWith(buscado)) return 0
  if (enElNombre.includes(buscado)) return 1
  if (descripcion !== null && paraBuscar(descripcion).includes(buscado)) return 2
  return null
}

/** Los que coinciden, primero los más relevantes y, entre iguales, por nombre. */
function buscarYOrdenar<T extends { nombre: string; descripcion: string | null }>(
  elementos: T[],
  busqueda: string,
): T[] {
  const buscado = paraBuscar(busqueda)
  return elementos
    .map((elemento) => ({
      elemento,
      puntaje: relevancia(buscado, elemento.nombre, elemento.descripcion),
    }))
    .filter((par): par is { elemento: T; puntaje: number } => par.puntaje !== null)
    .sort(
      (a, b) => a.puntaje - b.puntaje || a.elemento.nombre.localeCompare(b.elemento.nombre, 'es'),
    )
    .map((par) => par.elemento)
}

/**
 * Los productos agrupados por categoría (en el orden de la carta). Con búsqueda, solo
 * los que la tienen en el nombre o la descripción (sin importar tildes, mayúsculas ni
 * letras dobles), primero los que la tienen en el nombre. Sin búsqueda, por nombre.
 * Las categorías sin productos no aparecen.
 */
export function agruparProductos(productos: Producto[], busqueda = ''): GrupoDeProductos[] {
  const encontrados = buscarYOrdenar(productos, busqueda)

  return CATEGORIAS.map(({ categoria, nombre }) => ({
    categoria,
    nombre,
    productos: encontrados.filter((p) => p.categoria === categoria),
  })).filter((grupo) => grupo.productos.length > 0)
}

/** Las promos que tienen la búsqueda en el nombre o en lo que llevan (las del nombre primero). */
export function filtrarPromos(promos: Promo[], busqueda = ''): Promo[] {
  return buscarYOrdenar(promos, busqueda)
}
