import { describe, expect, it } from 'vitest'

import type { StockDeProducto } from '@/servicios/stock'
import { agruparStock, nivelDeStock } from '@/utilidades/stock'

const STOCK: StockDeProducto[] = [
  { producto_id: 1, nombre: 'Pollo', categoria: 'empanada_comun', cantidad: 12 },
  { producto_id: 2, nombre: 'Carne', categoria: 'empanada_comun', cantidad: 3 },
  { producto_id: 3, nombre: 'Flan', categoria: 'postre', cantidad: 0 },
  { producto_id: 4, nombre: 'Bondiola', categoria: 'empanada_especial', cantidad: 8 },
]

describe('nivelDeStock', () => {
  it('empanadas y fatay: poco es media docena o menos', () => {
    expect(nivelDeStock('empanada_comun', 7)).toBe('bien')
    expect(nivelDeStock('empanada_especial', 6)).toBe('poco')
    expect(nivelDeStock('fatay', 1)).toBe('poco')
    expect(nivelDeStock('fatay', 0)).toBe('sin')
  })

  it('postres: poco es 2 o menos', () => {
    expect(nivelDeStock('postre', 3)).toBe('bien')
    expect(nivelDeStock('postre', 2)).toBe('poco')
    expect(nivelDeStock('postre', 0)).toBe('sin')
  })

  it('un número negativo (no debería pasar) cuenta como sin stock', () => {
    expect(nivelDeStock('postre', -1)).toBe('sin')
  })
})

describe('agruparStock', () => {
  it('agrupa en el orden de la carta y ordena por nombre', () => {
    const grupos = agruparStock(STOCK)

    expect(grupos.map((g) => g.categoria)).toEqual([
      'empanada_comun',
      'empanada_especial',
      'postre',
    ])
    expect(grupos[0]!.productos.map((p) => p.nombre)).toEqual(['Carne', 'Pollo'])
  })

  it('filtra por nombre, sin importar tildes ni mayúsculas', () => {
    const grupos = agruparStock(STOCK, 'FLÁN')

    expect(grupos.flatMap((g) => g.productos.map((p) => p.nombre))).toEqual(['Flan'])
  })
})
