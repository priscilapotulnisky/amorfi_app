import { describe, expect, it } from 'vitest'

import { calcularVuelto, repartirPagos } from '@/utilidades/cobro'
import { formatearPrecio } from '@/utilidades/formato'

const VACIOS = { efectivo: '', transferencia: '' }

describe('repartirPagos', () => {
  it('sin dividir, todo va con el medio de los precios', () => {
    expect(repartirPagos('efectivo', 20000, false, VACIOS).pagos).toEqual({
      efectivo: 20000,
      transferencia: 0,
      credito: 0,
    })
    expect(repartirPagos('credito', 22000, false, VACIOS).pagos).toEqual({
      efectivo: 0,
      transferencia: 0,
      credito: 22000,
    })
  })

  it('dividido sin crédito: lo escrito en efectivo y el resto por transferencia', () => {
    const escritos = { efectivo: '12.000', transferencia: '' }
    expect(repartirPagos('efectivo', 20000, true, escritos).pagos).toEqual({
      efectivo: 12000,
      transferencia: 8000,
      credito: 0,
    })
  })

  it('dividido sin crédito: más que el total no vale', () => {
    const reparto = repartirPagos('efectivo', 20000, true, { efectivo: '25000', transferencia: '' })
    expect(reparto.pagos).toBeNull()
    expect(reparto.errores.efectivo).toContain(formatearPrecio(20000))
  })

  it('dividido con crédito: efectivo y transferencia, y el resto con crédito', () => {
    const escritos = { efectivo: '10000', transferencia: '5000' }
    expect(repartirPagos('credito', 22000, true, escritos).pagos).toEqual({
      efectivo: 10000,
      transferencia: 5000,
      credito: 7000,
    })
    // Vacío es cero.
    expect(repartirPagos('credito', 22000, true, VACIOS).pagos?.credito).toBe(22000)
  })

  it('dividido con crédito: algo tiene que quedar para el crédito', () => {
    const reparto = repartirPagos('credito', 22000, true, {
      efectivo: '20000',
      transferencia: '2000',
    })
    expect(reparto.pagos).toBeNull()
    expect(reparto.errores.efectivo).toContain('el resto va con crédito')
  })

  it('dividido con crédito: un monto mal escrito se marca en su campo', () => {
    const reparto = repartirPagos('credito', 22000, true, { efectivo: '', transferencia: 'mil' })
    expect(reparto.pagos).toBeNull()
    expect(reparto.errores.transferencia).toBeDefined()
  })
})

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
