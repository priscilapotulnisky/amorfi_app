import { describe, expect, it } from 'vitest'

import type { Producto, Promo } from '@/servicios/catalogo'
// La carta real (la misma que carga la API), para probar con los nombres de verdad.
import cartaReal from '../../../api/src/amorfi/datos/carta.json'
import { agruparProductos, filtrarPromos } from '@/utilidades/carta'
import { formatearPrecio, paraBuscar } from '@/utilidades/formato'

function producto(nombre: string, categoria: Producto['categoria'], extra: Partial<Producto> = {}) {
  return {
    id: Math.floor(Math.random() * 1e6),
    nombre,
    descripcion: null,
    categoria,
    precio_efectivo: 1000,
    precio_transferencia: 1000,
    activo: true,
    ...extra,
  } satisfies Producto
}

describe('formato', () => {
  it('los precios van en pesos, sin centavos y con punto de miles', () => {
    // Intl separa "$" del número con un espacio especial (que no se corta en dos líneas).
    expect(formatearPrecio(8500).replace(/\s/g, ' ')).toBe('$ 8.500')
    expect(formatearPrecio(254500).replace(/\s/g, ' ')).toBe('$ 254.500')
  })

  it('para buscar, sin tildes ni mayúsculas', () => {
    expect(paraBuscar('  Jamón y QUESO ')).toBe('jamon y queso')
  })

  it('para buscar, las letras dobles cuentan como una', () => {
    expect(paraBuscar('Muzzarella')).toBe(paraBuscar('muzarela'))
    expect(paraBuscar('Fugazzeta')).toBe(paraBuscar('fugazeta'))
  })
})

describe('agrupar la carta', () => {
  const productos = [
    producto('Humita', 'empanada_comun'),
    producto('Muzzarella', 'pizza', { descripcion: 'salsa, muzzarella' }),
    producto('Carne', 'empanada_comun'),
    producto('Flan', 'postre'),
    producto('Fugazzeta', 'pizza', { descripcion: 'cebolla, muzzarella' }),
  ]

  it('por categoría, en el orden de la carta, y por nombre', () => {
    const grupos = agruparProductos(productos)

    expect(grupos.map((g) => g.nombre)).toEqual(['Pizzas', 'Empanadas comunes', 'Postres'])
    expect(grupos[1]!.productos.map((p) => p.nombre)).toEqual(['Carne', 'Humita'])
  })

  it('busca en el nombre y en la descripción, sin importar tildes', () => {
    const grupos = agruparProductos(productos, 'CEBOLLA')

    expect(grupos).toHaveLength(1)
    expect(grupos[0]!.productos.map((p) => p.nombre)).toEqual(['Fugazzeta'])
  })

  it('primero los que lo tienen en el nombre, después en la descripción', () => {
    const grupos = agruparProductos(productos, 'muzzarella')

    expect(grupos[0]!.productos.map((p) => p.nombre)).toEqual(['Muzzarella', 'Fugazzeta'])
  })

  it('sin coincidencias no hay grupos', () => {
    expect(agruparProductos(productos, 'sushi')).toEqual([])
  })

  it('las promos se buscan por nombre y por lo que llevan', () => {
    const promos = [
      { nombre: 'Promo 1', descripcion: '2 x Muzzarella + 1 x Especial' },
      { nombre: 'Docena', descripcion: '12 x empanadas comunes (cualquier gusto)' },
    ] as Promo[]

    expect(filtrarPromos(promos, 'empanadas').map((p) => p.nombre)).toEqual(['Docena'])
    expect(filtrarPromos(promos, 'promo').map((p) => p.nombre)).toEqual(['Promo 1'])
  })
})

describe('con la carta real', () => {
  const productos = cartaReal.productos.map((p, i) => ({
    ...producto(p.nombre, p.categoria as Producto['categoria']),
    id: i + 1,
    descripcion: p.descripcion ?? null,
  }))

  it.each(['muzzarella', 'Muzarella', 'muzzarela', 'MUZZ'])(
    'buscar "%s" muestra primero la pizza Muzzarella',
    (busqueda) => {
      const pizzas = agruparProductos(productos, busqueda)[0]!

      expect(pizzas.nombre).toBe('Pizzas')
      expect(pizzas.productos[0]!.nombre).toBe('Muzzarella')
    },
  )

  it('"fugazeta" encuentra la Fugazzeta', () => {
    const pizzas = agruparProductos(productos, 'fugazeta')[0]!

    expect(pizzas.productos.map((p) => p.nombre)).toEqual(['Fugazzeta'])
  })
})
