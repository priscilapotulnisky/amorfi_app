import { afterEach, describe, expect, it, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'

import VistaStock from '@/vistas/VistaStock.vue'

import { errorDeApi, respuesta, simularFetch } from './ayudantes'

const STOCK = [
  { producto_id: 1, nombre: 'Pollo', categoria: 'empanada_comun', cantidad: 12 },
  { producto_id: 2, nombre: 'Carne', categoria: 'empanada_comun', cantidad: 3 },
  { producto_id: 3, nombre: 'Flan', categoria: 'postre', cantidad: 0 },
]

enableAutoUnmount(afterEach)

afterEach(() => {
  vi.unstubAllGlobals()
})

async function montar() {
  const vista = mount(VistaStock)
  await flushPromises()
  return vista
}

function fila(vista: Awaited<ReturnType<typeof montar>>, nombre: string) {
  return vista.findAll('.fila').find((f) => f.text().startsWith(nombre))!
}

describe('VistaStock', () => {
  it('muestra cuánto hay de cada producto, por categoría', async () => {
    simularFetch(respuesta(200, STOCK))
    const vista = await montar()

    expect(vista.findAll('.stock__subtitulo').map((t) => t.text())).toEqual([
      'Empanadas comunes',
      'Postres',
    ])
    expect(fila(vista, 'Pollo').get('.fila__cantidad').text()).toBe('12')
  })

  it('marca lo que queda poco y lo que no hay', async () => {
    simularFetch(respuesta(200, STOCK))
    const vista = await montar()

    expect(fila(vista, 'Pollo').classes()).toContain('fila--bien')
    expect(fila(vista, 'Carne').text()).toContain('Queda poco')
    expect(fila(vista, 'Flan').text()).toContain('Sin stock')
  })

  it('el buscador filtra', async () => {
    simularFetch(respuesta(200, STOCK))
    const vista = await montar()

    await vista.get('input').setValue('carne')

    expect(vista.findAll('.fila').map((f) => f.text())).toHaveLength(1)
  })

  it('si falla, muestra el error y deja reintentar', async () => {
    simularFetch(errorDeApi(500, 'error_del_servidor', 'Algo salió mal.'), respuesta(200, STOCK))
    const vista = await montar()
    expect(vista.text()).toContain('Algo salió mal.')

    await vista
      .findAll('button')
      .find((b) => b.text() === 'Reintentar')!
      .trigger('click')
    await flushPromises()

    expect(vista.findAll('.fila')).toHaveLength(3)
  })
})
