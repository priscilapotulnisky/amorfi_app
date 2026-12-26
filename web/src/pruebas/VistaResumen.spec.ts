import { afterEach, describe, expect, it, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'

import { formatearPrecio } from '@/utilidades/formato'
import { formatearUnidades, hoyEnArgentina, primerDiaDelMes } from '@/utilidades/historial'
import VistaResumen from '@/vistas/VistaResumen.vue'

import { errorDeApi, llamada, respuesta, simularFetch } from './ayudantes'

const LINEAS = [
  {
    producto_id: 2,
    nombre: 'Carne',
    categoria: 'empanada_comun',
    forma: null,
    unidades: 30,
    importe: 66000,
  },
  {
    producto_id: 1,
    nombre: 'Muzzarella',
    categoria: 'pizza',
    forma: 'piedra',
    unidades: 3.5,
    importe: 28000,
  },
  {
    producto_id: 1,
    nombre: 'Muzzarella',
    categoria: 'pizza',
    forma: 'molde',
    unidades: 1,
    importe: 8000,
  },
  { producto_id: null, nombre: 'Baño', categoria: null, forma: null, unidades: 2, importe: 1000 },
]

enableAutoUnmount(afterEach)

afterEach(() => {
  vi.unstubAllGlobals()
})

async function montar() {
  const vista = mount(VistaResumen)
  await flushPromises()
  return vista
}

function filas(vista: Awaited<ReturnType<typeof montar>>) {
  return vista.findAll('tbody tr').map((f) => f.findAll('th, td').map((c) => c.text()))
}

describe('ayudantes del resumen', () => {
  it('primer día del mes y unidades con media', () => {
    expect(primerDiaDelMes('2026-12-26')).toBe('2026-12-01')
    expect(formatearUnidades(3.5)).toBe('3,5')
    expect(formatearUnidades(30)).toBe('30')
  })
})

describe('VistaResumen', () => {
  it('pide lo que va del mes y muestra cada producto con sus totales', async () => {
    const fetch = simularFetch(respuesta(200, LINEAS))
    const vista = await montar()

    const hoy = hoyEnArgentina()
    expect(llamada(fetch, 0).direccion).toBe(
      `/api/resumen/productos?desde=${primerDiaDelMes(hoy)}&hasta=${hoy}`,
    )
    expect(filas(vista)).toEqual([
      ['Carne', '30', formatearPrecio(66000)],
      ['Muzzarella · Piedra', '3,5', formatearPrecio(28000)],
      ['Muzzarella · Molde', '1', formatearPrecio(8000)],
      ['Baño ítem libre', '2', formatearPrecio(1000)],
    ])
    expect(vista.get('tfoot').text()).toContain(formatearPrecio(103000))
    expect(vista.get('tfoot').text()).toContain('36,5')
  })

  it('el filtro de categoría muestra solo esa (y sus totales)', async () => {
    simularFetch(respuesta(200, LINEAS))
    const vista = await montar()

    await vista.get('select').setValue('pizza')
    expect(filas(vista).map((f) => f[0])).toEqual(['Muzzarella · Piedra', 'Muzzarella · Molde'])
    expect(vista.get('tfoot').text()).toContain(formatearPrecio(36000))

    await vista.get('select').setValue('libres')
    expect(filas(vista).map((f) => f[0])).toEqual(['Baño ítem libre'])
  })

  it('al cambiar las fechas, vuelve a pedir', async () => {
    const fetch = simularFetch(respuesta(200, LINEAS), respuesta(200, []))
    const vista = await montar()

    await vista.findAll('input[type=date]')[0]!.setValue('2026-11-01')
    await flushPromises()

    expect(llamada(fetch, 1).direccion).toContain('desde=2026-11-01')
    expect(vista.text()).toContain('No se vendió nada en esas fechas.')
  })

  it('con "Desde" después de "Hasta" avisa y no pide nada', async () => {
    const fetch = simularFetch(respuesta(200, LINEAS))
    const vista = await montar()

    await vista.findAll('input[type=date]')[0]!.setValue('2099-01-01')
    await flushPromises()

    expect(fetch).toHaveBeenCalledTimes(1)
    expect(vista.text()).toContain('con "Desde" antes que "Hasta"')
  })

  it('si falla, muestra el error y deja reintentar', async () => {
    simularFetch(errorDeApi(500, 'error_del_servidor', 'Algo salió mal.'), respuesta(200, LINEAS))
    const vista = await montar()
    expect(vista.text()).toContain('Algo salió mal.')

    await vista
      .findAll('button')
      .find((b) => b.text() === 'Reintentar')!
      .trigger('click')
    await flushPromises()

    expect(filas(vista)).toHaveLength(4)
  })
})
