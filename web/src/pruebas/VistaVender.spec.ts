import { afterEach, describe, expect, it, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'

import VistaVender from '@/vistas/VistaVender.vue'

import { errorDeApi, llamada, respuesta, simularFetch } from './ayudantes'

const CAJA = {
  id: 1,
  abierta: true,
  abierta_en: '2026-12-26T12:00:00Z',
  abierta_por_id: 1,
  efectivo_inicial: 15000,
  transferencia_inicial: 0,
  cerrada_en: null,
  cerrada_por_id: null,
  cantidad_de_ventas: 0,
  ventas_efectivo: 0,
  ventas_transferencia: 0,
  total_vendido: 0,
  gastos_efectivo: 0,
  gastos_transferencia: 0,
  efectivo_esperado: 15000,
  transferencia_esperada: 0,
  gastos: [],
}

const SIN_CAJA = () => errorDeApi(404, 'no_hay_caja_abierta', 'No hay ninguna caja abierta.')

enableAutoUnmount(afterEach)

afterEach(() => {
  vi.unstubAllGlobals()
})

async function montar() {
  const vista = mount(VistaVender)
  await flushPromises()
  return vista
}

/** Completa los dos montos del formulario de apertura y lo envía. */
async function abrirCon(vista: ReturnType<typeof mount>, efectivo: string, transferencia: string) {
  const [campoEfectivo, campoTransferencia] = vista.findAll('input')
  await campoEfectivo!.setValue(efectivo)
  await campoTransferencia!.setValue(transferencia)
  await vista.get('form').trigger('submit')
  await flushPromises()
}

describe('VistaVender: la caja', () => {
  it('con la caja abierta, no pide abrirla', async () => {
    simularFetch(respuesta(200, CAJA))
    const vista = await montar()

    expect(vista.text()).toContain('Caja abierta')
    expect(vista.text()).not.toContain('Abrir la caja')
  })

  it('sin caja, pide abrirla; al abrirla, sigue', async () => {
    const fetch = simularFetch(SIN_CAJA(), respuesta(201, CAJA))
    const vista = await montar()
    expect(vista.text()).toContain('Abrir la caja')

    await abrirCon(vista, '15.000', '0')

    const pedido = llamada(fetch, 1)
    expect([pedido.metodo, pedido.direccion]).toEqual(['POST', '/api/caja'])
    expect(pedido.cuerpo).toEqual({ efectivo_inicial: 15000, transferencia_inicial: 0 })
    expect(vista.text()).toContain('Caja abierta')
  })

  it('un monto mal escrito no se manda', async () => {
    const fetch = simularFetch(SIN_CAJA())
    const vista = await montar()

    await abrirCon(vista, 'quince', '')

    expect(fetch).toHaveBeenCalledTimes(1) // solo la consulta inicial
    expect(vista.text()).toContain('Un monto en pesos')
  })

  it('si otra persona la abrió recién, sigue con esa caja', async () => {
    simularFetch(
      SIN_CAJA(),
      errorDeApi(409, 'caja_ya_abierta', 'Ya hay una caja abierta.'),
      respuesta(200, CAJA),
    )
    const vista = await montar()

    await abrirCon(vista, '0', '0')

    expect(vista.text()).toContain('Caja abierta')
    expect(vista.text()).not.toContain('Ya hay una caja abierta')
  })

  it('si falla la consulta, muestra el error y deja reintentar', async () => {
    simularFetch(errorDeApi(500, 'error_del_servidor', 'Algo salió mal.'), respuesta(200, CAJA))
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
