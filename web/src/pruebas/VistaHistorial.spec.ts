import { afterEach, describe, expect, it, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'

import { formatearPrecio } from '@/utilidades/formato'
import { hoyEnArgentina } from '@/utilidades/historial'
import VistaHistorial from '@/vistas/VistaHistorial.vue'

import { errorDeApi, llamada, respuesta, simularFetch } from './ayudantes'

function venta(id: number, cambios: Record<string, unknown> = {}) {
  return {
    id,
    creada_en: '2026-12-26T23:35:00Z', // 20:35 en Argentina
    usuario_id: 1,
    caja_id: 1,
    medio_de_precios: 'efectivo',
    subtotal: 16000,
    descuento_promos: 0,
    descuento: 0,
    total: 16000,
    pagado_efectivo: 16000,
    pagado_transferencia: 0,
    cliente: null,
    nota: null,
    anulada: false,
    anulada_en: null,
    anulada_por_id: null,
    items: [
      {
        id: id * 10,
        tipo: 'producto',
        producto_id: 1,
        segundo_producto_id: null,
        nombre: 'Muzzarella',
        cantidad: 2,
        precio_unitario: 8000,
        subtotal: 16000,
      },
    ],
    promos_aplicadas: [],
    ...cambios,
  }
}

function pagina(ventas: unknown[], total = ventas.length, numero = 1) {
  return { resultados: ventas, total, pagina: numero, por_pagina: 50 }
}

enableAutoUnmount(afterEach)

afterEach(() => {
  vi.unstubAllGlobals()
})

async function montar() {
  const vista = mount(VistaHistorial)
  await flushPromises()
  return vista
}

describe('VistaHistorial', () => {
  it('pide las ventas de hoy y las muestra', async () => {
    const fetch = simularFetch(respuesta(200, pagina([venta(2, { cliente: 'Juan' }), venta(1)])))
    const vista = await montar()

    const hoy = hoyEnArgentina()
    expect(llamada(fetch, 0).direccion).toBe(
      `/api/ventas?desde=${hoy}&hasta=${hoy}&pagina=1&por_pagina=50`,
    )
    expect(vista.text()).toContain('2 ventas')
    const primera = vista.get('.venta')
    expect(primera.text()).toContain('20:35')
    expect(primera.text()).toContain('2 Muzzarella')
    expect(primera.text()).toContain('Efectivo · Juan')
    expect(primera.text()).toContain(formatearPrecio(16000))
  })

  it('las anuladas se marcan', async () => {
    simularFetch(respuesta(200, pagina([venta(1, { anulada: true })])))
    const vista = await montar()

    expect(vista.get('.venta').classes()).toContain('venta--anulada')
    expect(vista.get('.venta').text()).toContain('Anulada')
  })

  it('al elegir otro día, pide ese día', async () => {
    const fetch = simularFetch(respuesta(200, pagina([venta(1)])), respuesta(200, pagina([])))
    const vista = await montar()

    await vista.get('input[type=date]').setValue('2026-12-20')
    await flushPromises()

    expect(llamada(fetch, 1).direccion).toContain('desde=2026-12-20&hasta=2026-12-20')
    expect(vista.text()).toContain('No hay ventas ese día.')
  })

  it('"Ver más" trae la página siguiente y la suma a la lista', async () => {
    const fetch = simularFetch(
      respuesta(200, pagina([venta(3), venta(2)], 3)),
      respuesta(200, pagina([venta(1)], 3, 2)),
    )
    const vista = await montar()
    expect(vista.findAll('.venta')).toHaveLength(2)

    await vista
      .findAll('button')
      .find((b) => b.text() === 'Ver más (1)')!
      .trigger('click')
    await flushPromises()

    expect(llamada(fetch, 1).direccion).toContain('pagina=2')
    expect(vista.findAll('.venta')).toHaveLength(3)
    expect(vista.text()).not.toContain('Ver más')
  })

  it('al tocar una venta se abre su detalle; al anularla queda tachada', async () => {
    simularFetch(
      respuesta(200, pagina([venta(1)])),
      respuesta(200, venta(1, { anulada: true, anulada_en: '2026-12-26T23:50:00Z' })),
    )
    const vista = await montar()

    await vista.get('button.venta').trigger('click')
    expect(vista.find('dialog').exists()).toBe(true)

    const enLaVentana = (texto: string) =>
      vista
        .get('dialog')
        .findAll('button')
        .find((b) => b.text() === texto)!
    await enLaVentana('Anular venta').trigger('click')
    await enLaVentana('Sí, anular').trigger('click')
    await flushPromises()

    expect(vista.find('dialog').exists()).toBe(false)
    expect(vista.get('button.venta').classes()).toContain('venta--anulada')
  })

  it('si falla, muestra el error y deja reintentar', async () => {
    simularFetch(
      errorDeApi(500, 'error_del_servidor', 'Algo salió mal.'),
      respuesta(200, pagina([venta(1)])),
    )
    const vista = await montar()
    expect(vista.text()).toContain('Algo salió mal.')

    await vista
      .findAll('button')
      .find((b) => b.text() === 'Reintentar')!
      .trigger('click')
    await flushPromises()

    expect(vista.findAll('.venta')).toHaveLength(1)
  })
})
