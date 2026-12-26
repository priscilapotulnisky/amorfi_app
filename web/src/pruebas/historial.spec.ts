import { describe, expect, it } from 'vitest'

import type { Venta } from '@/servicios/ventas'
import type { FormaDePizza } from '@/servicios/ventas'
import { hoyEnArgentina, resumirItems, textoDelPago } from '@/utilidades/historial'

function item(nombre: string, cantidad = 1, forma: FormaDePizza | null = null) {
  return {
    id: 1,
    tipo: 'producto' as const,
    producto_id: 1,
    segundo_producto_id: null,
    forma,
    nombre,
    cantidad,
    precio_unitario: 1000,
    subtotal: 1000 * cantidad,
  }
}

function venta(cambios: Partial<Venta> = {}): Venta {
  return {
    id: 1,
    creada_en: '2026-12-26T23:00:00Z',
    usuario_id: 1,
    caja_id: 1,
    medio_de_precios: 'efectivo',
    subtotal: 1000,
    descuento_promos: 0,
    descuento: 0,
    total: 1000,
    pagado_efectivo: 1000,
    pagado_transferencia: 0,
    pagado_credito: 0,
    cliente: null,
    nota: null,
    anulada: false,
    anulada_en: null,
    anulada_por_id: null,
    items: [item('Muzzarella')],
    promos_aplicadas: [],
    ...cambios,
  }
}

describe('hoyEnArgentina', () => {
  it('a las 23 de Argentina (02 UTC del día siguiente) sigue siendo el mismo día', () => {
    expect(hoyEnArgentina(new Date('2026-12-27T02:00:00Z'))).toBe('2026-12-26')
  })
})

describe('resumirItems', () => {
  it('nombra cada ítem con su cantidad (si es más de uno)', () => {
    expect(resumirItems(venta({ items: [item('Muzzarella', 2), item('Baño')] }))).toBe(
      '2 Muzzarella, Baño',
    )
  })

  it('las pizzas dicen su forma', () => {
    const items = [item('Muzzarella', 2, 'piedra'), item('Especial', 1, 'molde')]
    expect(resumirItems(venta({ items }))).toBe('2 Muzzarella · Piedra, Especial · Molde')
  })

  it('con muchos ítems, nombra los primeros y cuenta el resto', () => {
    const items = ['A', 'B', 'C', 'D', 'E'].map((nombre) => item(nombre))
    expect(resumirItems(venta({ items }))).toBe('A, B, C y 2 más')
  })
})

describe('textoDelPago', () => {
  it('un solo medio, o "Dividido"', () => {
    expect(textoDelPago(venta())).toBe('Efectivo')
    expect(textoDelPago(venta({ pagado_efectivo: 0, pagado_transferencia: 1000 }))).toBe(
      'Mercado Pago',
    )
    expect(textoDelPago(venta({ pagado_efectivo: 400, pagado_transferencia: 600 }))).toBe(
      'Dividido',
    )
  })

  it('con crédito: "Crédito", o "Dividido" si fue parte y parte', () => {
    expect(textoDelPago(venta({ pagado_efectivo: 0, pagado_credito: 1100 }))).toBe('Crédito')
    expect(textoDelPago(venta({ pagado_efectivo: 500, pagado_credito: 600 }))).toBe('Dividido')
  })
})
