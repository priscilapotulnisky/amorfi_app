import { afterEach, describe, expect, it, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'

import { formatearFechaYHora, formatearHora, formatearPrecio } from '@/utilidades/formato'
import VistaCaja from '@/vistas/VistaCaja.vue'

import { errorDeApi, respuesta, simularFetch } from './ayudantes'

const CAJA_ABIERTA = {
  id: 1,
  abierta: true,
  abierta_en: '2026-12-26T14:05:00Z', // 11:05 en Argentina
  abierta_por_id: 1,
  efectivo_inicial: 10000,
  transferencia_inicial: 5000,
  cerrada_en: null,
  cerrada_por_id: null,
  cantidad_de_ventas: 3,
  ventas_efectivo: 30000,
  ventas_transferencia: 20000,
  total_vendido: 50000,
  gastos_efectivo: 4000,
  gastos_transferencia: 0,
  efectivo_esperado: 36000,
  transferencia_esperada: 25000,
  gastos: [],
}

enableAutoUnmount(afterEach)

afterEach(() => {
  vi.unstubAllGlobals()
})

async function montar() {
  const vista = mount(VistaCaja)
  await flushPromises()
  return vista
}

describe('formato de fechas', () => {
  it('muestra la hora de Argentina', () => {
    expect(formatearHora('2026-12-26T23:35:00Z')).toBe('20:35')
    expect(formatearFechaYHora('2026-12-26T23:35:00Z')).toContain('20:35')
  })
})

describe('VistaCaja', () => {
  it('muestra los números de la caja abierta y cuánto debería haber', async () => {
    simularFetch(respuesta(200, CAJA_ABIERTA))
    const vista = await montar()

    const filas = vista.findAll('tr').map((f) => f.findAll('th, td').map((c) => c.text()))
    expect(filas).toEqual([
      ['Concepto', 'Efectivo', 'Mercado Pago'],
      ['Inicial', formatearPrecio(10000), formatearPrecio(5000)],
      ['Ventas', `+ ${formatearPrecio(30000)}`, `+ ${formatearPrecio(20000)}`],
      ['Gastos', `− ${formatearPrecio(4000)}`, `− ${formatearPrecio(0)}`],
      ['Debería haber', formatearPrecio(36000), formatearPrecio(25000)],
    ])
    expect(vista.text()).toContain('3 ventas')
    expect(vista.text()).toContain('desde')
    expect(vista.text()).toContain('11:05')
  })

  it('sin caja abierta, deja abrirla', async () => {
    simularFetch(errorDeApi(404, 'no_hay_caja_abierta'), respuesta(201, CAJA_ABIERTA))
    const vista = await montar()
    expect(vista.text()).toContain('Abrir la caja')

    const [efectivo, transferencia] = vista.findAll('input')
    await efectivo!.setValue('10000')
    await transferencia!.setValue('5000')
    await vista.get('form').trigger('submit')
    await flushPromises()

    expect(vista.text()).toContain('Caja abierta')
  })

  it('si falla, muestra el error y deja reintentar', async () => {
    simularFetch(
      errorDeApi(500, 'error_del_servidor', 'Algo salió mal.'),
      respuesta(200, CAJA_ABIERTA),
    )
    const vista = await montar()
    expect(vista.text()).toContain('Algo salió mal.')

    await vista
      .findAll('button')
      .find((b) => b.text() === 'Reintentar')!
      .trigger('click')
    await flushPromises()

    expect(vista.text()).toContain('Caja abierta')
  })
})
