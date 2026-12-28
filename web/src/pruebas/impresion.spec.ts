import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'

import { useImpresion } from '@/almacenes/impresion'
import ComandaImpresa from '@/componentes/ComandaImpresa.vue'
import type { Comanda } from '@/utilidades/comanda'
import { formatearFechaYHora } from '@/utilidades/formato'

const COMANDA: Comanda = {
  titulo: 'PEDIDO #5',
  momento: '2026-12-27T23:35:00Z',
  cliente: 'Juan',
  nota: 'sin aceitunas',
  grupos: [
    { titulo: 'PIZZAS', renglones: [{ cantidad: 2, nombre: 'Cantimpalo · Piedra' }] },
    { titulo: 'EMPANADAS', renglones: [{ cantidad: 3, nombre: 'Cantimpalo' }] },
  ],
}

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  vi.restoreAllMocks()
})

describe('ComandaImpresa', () => {
  it('muestra el título, el momento, el cliente, cada grupo con sus renglones y la nota', () => {
    const vista = mount(ComandaImpresa, { props: { comanda: COMANDA } })

    expect(vista.get('h1').text()).toBe('PEDIDO #5')
    expect(vista.text()).toContain(formatearFechaYHora(COMANDA.momento))
    expect(vista.text()).toContain('Cliente: Juan')
    const filas = vista.findAll('tr').map((r) => r.findAll('th, td').map((c) => c.text()))
    expect(filas).toEqual([
      ['PIZZAS'],
      ['2', 'Cantimpalo · Piedra'],
      ['EMPANADAS'],
      ['3', 'Cantimpalo'],
    ])
    expect(vista.text()).toContain('Nota: sin aceitunas')
    expect(vista.text()).not.toContain('$') // la cocina no necesita los precios
  })

  it('sin cliente ni nota, no los muestra', () => {
    const vista = mount(ComandaImpresa, {
      props: { comanda: { ...COMANDA, cliente: null, nota: null } },
    })

    expect(vista.text()).not.toContain('Cliente')
    expect(vista.text()).not.toContain('Nota')
  })
})

describe('imprimirComanda', () => {
  it('pone la comanda en la zona de impresión y después abre la ventana de imprimir', async () => {
    const impresion = useImpresion()
    let comandaAlImprimir: Comanda | null = null
    vi.spyOn(window, 'print').mockImplementation(() => {
      comandaAlImprimir = impresion.comanda
    })

    await impresion.imprimirComanda(COMANDA)

    expect(window.print).toHaveBeenCalledTimes(1)
    expect(comandaAlImprimir).toEqual(COMANDA)
  })
})
