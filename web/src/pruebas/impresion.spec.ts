import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { createPinia, setActivePinia } from 'pinia'

import { useImpresion } from '@/almacenes/impresion'
import ComandaImpresa from '@/componentes/ComandaImpresa.vue'
import TicketDeCaja from '@/componentes/TicketDeCaja.vue'
import type { Caja } from '@/servicios/caja'
import type { Comanda } from '@/utilidades/comanda'
import { formatearFechaYHora, formatearPrecio } from '@/utilidades/formato'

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

describe('TicketDeCaja', () => {
  const MOVIMIENTO = {
    caja_id: 1,
    creado_en: '2026-12-27T20:00:00Z',
    usuario_id: 1,
    anulado: false,
    anulado_en: null,
    anulado_por_id: null,
  }
  const CERRADA: Caja = {
    id: 1,
    abierta: false,
    abierta_en: '2026-12-27T14:05:00Z', // 11:05 en Argentina
    abierta_por_id: 1,
    efectivo_inicial: 10000,
    transferencia_inicial: 20000,
    cerrada_en: '2026-12-28T02:40:00Z', // 23:40 en Argentina
    cerrada_por_id: 1,
    cantidad_de_ventas: 32,
    ventas_efectivo: 85500,
    ventas_transferencia: 97750,
    ventas_credito: 22550,
    total_vendido: 205800,
    gastos_efectivo: 4000,
    gastos_transferencia: 0,
    ingresos_efectivo: 5000,
    ingresos_transferencia: 0,
    efectivo_esperado: 96500,
    transferencia_esperada: 140300,
    gastos: [
      { ...MOVIMIENTO, id: 1, descripcion: 'Hielo', monto: 4000, medio: 'efectivo' },
      {
        ...MOVIMIENTO,
        id: 2,
        descripcion: 'Anulado',
        monto: 999,
        medio: 'efectivo',
        anulado: true,
        anulado_en: '2026-12-27T21:00:00Z',
        anulado_por_id: 1,
      },
    ],
    ingresos: [
      { ...MOVIMIENTO, id: 3, descripcion: 'Cambio Juan', monto: 5000, medio: 'efectivo' },
    ],
  }

  /** Las filas de cada tabla del ticket, como texto. */
  function filas(caja: Caja) {
    const vista = mount(TicketDeCaja, { props: { caja } })
    return {
      vista,
      tablas: vista
        .findAll('table')
        .map((t) => t.findAll('tr').map((r) => r.findAll('th, td').map((c) => c.text()))),
    }
  }

  it('el cierre: un bloque por medio, lo vendido y los gastos e ingresos vigentes', () => {
    const { vista, tablas } = filas(CERRADA)

    expect(vista.get('h1').text()).toBe('CIERRE DE CAJA')
    expect(vista.text()).toContain(`${formatearFechaYHora(CERRADA.abierta_en)} a 23:40`)
    expect(tablas[0]).toEqual([
      ['EFECTIVO'],
      ['Inicial', formatearPrecio(10000)],
      ['+ Ventas', formatearPrecio(85500)],
      ['+ Ingresos', formatearPrecio(5000)],
      ['− Gastos', formatearPrecio(4000)],
      ['Había', formatearPrecio(96500)],
    ])
    // Mercado Pago: las ventas incluyen lo cobrado con crédito, y se aclara.
    expect(tablas[1]![2]).toEqual(['+ Ventas', formatearPrecio(97750 + 22550)])
    expect(vista.text()).toContain(`incluye ${formatearPrecio(22550)} con crédito`)
    expect(vista.text()).toContain(`32 ventas · vendido ${formatearPrecio(205800)}`)
    expect(tablas[2]).toEqual([
      ['GASTOS'],
      ['Hielo (Ef.)', formatearPrecio(4000)],
      ['INGRESOS'],
      ['Cambio Juan (Ef.)', formatearPrecio(5000)],
    ])
    expect(vista.text()).not.toContain('Anulado') // los anulados no salen
  })

  it('una caja abierta dice "Debería haber"; sin ingresos ni gastos, no muestra esas partes', () => {
    const abierta: Caja = {
      ...CERRADA,
      abierta: true,
      cerrada_en: null,
      cerrada_por_id: null,
      ventas_credito: 0,
      ingresos_efectivo: 0,
      gastos: [],
      ingresos: [],
    }
    const { vista, tablas } = filas(abierta)

    expect(vista.get('h1').text()).toBe('CAJA ABIERTA')
    expect(tablas).toHaveLength(2)
    expect(tablas[0]!.map((f) => f[0])).toEqual([
      'EFECTIVO',
      'Inicial',
      '+ Ventas',
      '− Gastos',
      'Debería haber',
    ])
    expect(vista.text()).not.toContain('crédito')
  })
})

describe('imprimirCaja', () => {
  it('deja el ticket de caja listo y abre la ventana de imprimir', async () => {
    const impresion = useImpresion()
    vi.spyOn(window, 'print').mockImplementation(() => {})
    const caja = { id: 1 } as Caja

    await impresion.imprimirCaja(caja)

    expect(window.print).toHaveBeenCalledTimes(1)
    expect(impresion.ticket).toEqual({ tipo: 'caja', caja })
    expect(impresion.comanda).toBeNull()
  })
})
