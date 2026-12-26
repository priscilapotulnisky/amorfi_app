import { describe, expect, it } from 'vitest'

import type { Producto, Promo } from '@/servicios/catalogo'
import {
  eleccionCompleta,
  loQueFalta,
  loQueSeSuma,
  nombreDePizza,
  precioDePromo,
  promoParaElegir,
  type EleccionDePromo,
} from '@/utilidades/elegirPromo'

function producto(id: number, nombre: string, categoria: Producto['categoria']): Producto {
  return {
    id,
    nombre,
    descripcion: null,
    categoria,
    precio_efectivo: 1000,
    precio_transferencia: 1000,
    activo: true,
  }
}

const MUZZA = producto(1, 'Muzzarella', 'pizza')
const ESPECIAL = producto(2, 'Especial', 'pizza')
const POLLO = producto(3, 'Pollo', 'empanada_comun')
const CARNE = producto(4, 'Carne', 'empanada_comun')
const BONDIOLA = producto(5, 'Bondiola', 'empanada_especial')
const FLAN = producto(6, 'Flan', 'postre')
const CARTA = [MUZZA, ESPECIAL, POLLO, CARNE, BONDIOLA, FLAN]

function promo(componentes: Promo['componentes'], cambios: Partial<Promo> = {}): Promo {
  return {
    id: 7,
    nombre: 'Promo 7',
    descripcion: '',
    precio_efectivo: 19500,
    precio_transferencia: 20500,
    activo: true,
    componentes,
    ...cambios,
  }
}

// Promo 7: una Muzzarella y 6 empanadas comunes.
const PROMO_7 = promo([
  { producto_id: 1, categoria: null, cantidad: 1 },
  { producto_id: null, categoria: 'empanada_comun', cantidad: 6 },
])
// Como la promo 6: 2 Muzzarella y 1 Especial.
const VARIAS = promo([
  { producto_id: 1, categoria: null, cantidad: 2 },
  { producto_id: 2, categoria: null, cantidad: 1 },
])

const NADA: EleccionDePromo = { formas: {}, gustos: {} }

describe('promoParaElegir', () => {
  it('una fila por pizza (las iguales numeradas) y los gustos de la categoría', () => {
    const armada = promoParaElegir(VARIAS, CARTA)!

    expect(armada.pizzas.map(nombreDePizza)).toEqual(['Muzzarella 1', 'Muzzarella 2', 'Especial'])
    expect(new Set(armada.pizzas.map((p) => p.clave)).size).toBe(3)

    const conEmpanadas = promoParaElegir(PROMO_7, CARTA)!
    expect(conEmpanadas.gustos).toEqual([
      { categoria: 'empanada_comun', cantidad: 6, opciones: [CARNE, POLLO] }, // por nombre
    ])
  })

  it('un producto que no es pizza va fijo (no hay nada que elegir)', () => {
    const armada = promoParaElegir(
      promo([{ producto_id: 6, categoria: null, cantidad: 2 }]),
      CARTA,
    )!

    expect(armada.fijos).toEqual([{ producto: FLAN, cantidad: 2 }])
    expect(armada.pizzas).toEqual([])
  })

  it('sin alguno de sus productos en la carta (desactivado), no se puede armar', () => {
    expect(promoParaElegir(VARIAS, [MUZZA, POLLO])).toBeNull()
    expect(promoParaElegir(PROMO_7, [MUZZA, BONDIOLA])).toBeNull() // ningún gusto común
  })
})

describe('precioDePromo', () => {
  it('según el medio; con crédito, transferencia + 10%', () => {
    expect(precioDePromo(PROMO_7, 'efectivo')).toBe(19500)
    expect(precioDePromo(PROMO_7, 'transferencia')).toBe(20500)
    expect(precioDePromo(PROMO_7, 'credito')).toBe(22550)
  })

  it('una promo solo en efectivo no tiene precio con los otros medios', () => {
    const docena = promo([], { precio_transferencia: null })

    expect(precioDePromo(docena, 'efectivo')).toBe(19500)
    expect(precioDePromo(docena, 'transferencia')).toBeNull()
    expect(precioDePromo(docena, 'credito')).toBeNull()
  })
})

describe('elegir', () => {
  const armada = promoParaElegir(PROMO_7, CARTA)!
  const [pizza] = armada.pizzas

  it('dice cuántas formas y cuántas empanadas faltan', () => {
    expect(loQueFalta(armada, NADA)).toEqual({ formas: 1, empanadas: 6 })
    expect(loQueFalta(armada, { formas: {}, gustos: { 3: 4 } })).toEqual({
      formas: 1,
      empanadas: 2,
    })
  })

  it('completa: cada pizza con su forma y justo las empanadas que lleva', () => {
    const formas = { [pizza!.clave]: 'molde' as const }

    expect(eleccionCompleta(armada, { formas, gustos: { 3: 4, 4: 2 } })).toBe(true)
    expect(eleccionCompleta(armada, { formas, gustos: { 3: 4, 4: 1 } })).toBe(false)
    expect(eleccionCompleta(armada, { formas, gustos: { 3: 4, 4: 3 } })).toBe(false) // de más
    expect(eleccionCompleta(armada, { formas: {}, gustos: { 3: 6 } })).toBe(false)
  })

  it('lo que se suma: cada cosa con su cantidad (y nada si no está completa)', () => {
    const formas = { [pizza!.clave]: 'molde' as const }

    expect(loQueSeSuma(armada, { formas, gustos: { 3: 4, 4: 2 } })).toEqual([
      { producto: MUZZA, forma: 'molde', cantidad: 1 },
      { producto: CARNE, forma: null, cantidad: 2 },
      { producto: POLLO, forma: null, cantidad: 4 },
    ])
    expect(loQueSeSuma(armada, NADA)).toEqual([])
  })

  it('las pizzas iguales de la misma forma se juntan', () => {
    const varias = promoParaElegir(VARIAS, CARTA)!
    const [m1, m2, especial] = varias.pizzas
    const formas = { [m1!.clave]: 'piedra' as const, [m2!.clave]: 'piedra' as const }

    expect(
      loQueSeSuma(varias, { formas: { ...formas, [especial!.clave]: 'molde' }, gustos: {} }),
    ).toEqual([
      { producto: MUZZA, forma: 'piedra', cantidad: 2 },
      { producto: ESPECIAL, forma: 'molde', cantidad: 1 },
    ])
  })
})
