import { describe, expect, it } from 'vitest'

import { calcularVuelto } from '@/utilidades/cobro'

describe('calcularVuelto', () => {
  it('da la diferencia entre lo que paga y lo que se cobra', () => {
    expect(calcularVuelto('20000', 14500)).toEqual({ estado: 'vuelto', monto: 5500 })
    expect(calcularVuelto('$ 20.000', 14500)).toEqual({ estado: 'vuelto', monto: 5500 })
  })

  it('si paga justo, el vuelto es cero', () => {
    expect(calcularVuelto('14500', 14500)).toEqual({ estado: 'vuelto', monto: 0 })
  })

  it('si da menos, dice cuánto falta', () => {
    expect(calcularVuelto('10000', 14500)).toEqual({ estado: 'falta', monto: 4500 })
  })

  it('vacío no es un error: se cobra justo', () => {
    expect(calcularVuelto('  ', 14500)).toEqual({ estado: 'vacio' })
  })

  it('lo que no es un monto no vale', () => {
    expect(calcularVuelto('veinte mil', 14500)).toEqual({ estado: 'invalido' })
    expect(calcularVuelto('20000,50', 14500)).toEqual({ estado: 'invalido' })
  })
})
