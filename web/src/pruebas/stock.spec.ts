import { describe, expect, it } from 'vitest'

import type { StockDeProducto } from '@/servicios/stock'
import { agruparStock, describirItems, leerProduccion, nivelDeStock } from '@/utilidades/stock'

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

describe('leerProduccion', () => {
  it('toma lo escrito y saltea los vacíos', () => {
    expect(leerProduccion({ 1: '24', 2: '', 3: ' 6 ' })).toEqual({
      items: [
        { producto_id: 1, cantidad: 24 },
        { producto_id: 3, cantidad: 6 },
      ],
      errores: {},
    })
  })

  it('marca lo que no es un número entre 1 y 1000', () => {
    const { items, errores } = leerProduccion({ 1: '0', 2: 'doce', 3: '1001', 4: '2.5', 5: '12' })

    expect(Object.keys(errores)).toEqual(['1', '2', '3', '4'])
    expect(items).toEqual([{ producto_id: 5, cantidad: 12 }])
  })
})

describe('describirItems', () => {
  it('pone cada producto con su cantidad, en una línea', () => {
    expect(
      describirItems([
        { producto_id: 1, nombre: 'Carne', categoria: 'empanada_comun', cantidad: 2 },
        { producto_id: 3, nombre: 'Flan', categoria: 'postre', cantidad: 1 },
      ]),
    ).toBe('2 Carne, 1 Flan')
  })
})
