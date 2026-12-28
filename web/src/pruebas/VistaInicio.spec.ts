import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount, RouterLinkStub } from '@vue/test-utils'
import { createPinia, setActivePinia, type Pinia } from 'pinia'

import { useSesion } from '@/almacenes/sesion'
import { formatearPrecio } from '@/utilidades/formato'
import VistaInicio from '@/vistas/VistaInicio.vue'

import { ANA, errorDeApi, respuesta, simularFetch } from './ayudantes'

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
  ventas_credito: 0,
  total_vendido: 50000,
  gastos_efectivo: 4000,
  gastos_transferencia: 0,
  ingresos_efectivo: 0,
  ingresos_transferencia: 0,
  ingresos: [],
  efectivo_esperado: 36000,
  transferencia_esperada: 25000,
  gastos: [],
}

const STOCK = [
  { producto_id: 1, nombre: 'Jamón y queso', categoria: 'empanada_comun', cantidad: 4 },
  { producto_id: 2, nombre: 'Carne', categoria: 'empanada_comun', cantidad: 30 },
  { producto_id: 3, nombre: 'Flan', categoria: 'postre', cantidad: 0 },
  { producto_id: 4, nombre: 'Tiramisú', categoria: 'postre', cantidad: 3 },
]

let pinia: Pinia

beforeEach(() => {
  pinia = createPinia()
  setActivePinia(pinia)
  useSesion().usuario = { ...ANA }
})

enableAutoUnmount(afterEach)

afterEach(() => {
  vi.unstubAllGlobals()
})

// Los accesos directos son RouterLink: en estas pruebas no hace falta un router de verdad.
async function montar() {
  const vista = mount(VistaInicio, {
    global: { plugins: [pinia], stubs: { RouterLink: RouterLinkStub } },
  })
  await flushPromises()
  return vista
}

describe('VistaInicio', () => {
  it('saluda y muestra cuánto se vendió en la caja abierta', async () => {
    simularFetch(respuesta(200, CAJA_ABIERTA), respuesta(200, []))
    const vista = await montar()

    expect(vista.get('h1').text()).toBe('Hola, Ana')
    expect(vista.text()).toContain('Abierta desde las 11:05')
    const numeros = vista.findAll('.numero').map((n) => n.get('dd').text())
    expect(numeros).toEqual([
      formatearPrecio(50000),
      '3',
      formatearPrecio(36000),
      formatearPrecio(25000),
    ])
  })

  it('sin caja abierta, lo avisa', async () => {
    simularFetch(errorDeApi(404, 'no_hay_caja_abierta'), respuesta(200, []))
    const vista = await montar()

    expect(vista.text()).toContain('No hay caja abierta')
  })

  it('lista lo que está sin stock o con poco, primero lo que falta', async () => {
    simularFetch(respuesta(200, CAJA_ABIERTA), respuesta(200, STOCK))
    const vista = await montar()

    const filas = vista.findAll('.faltante').map((f) => f.findAll('span').map((s) => s.text()))
    expect(filas).toEqual([
      ['Flan', 'Sin stock'],
      ['Jamón y queso', 'Quedan 4'],
    ])
    // 3 tiramisús no es poco (el límite de los postres es 2) y 30 de carne tampoco.
    expect(vista.text()).not.toContain('Tiramisú')
  })

  it('con todo bien de stock, lo dice', async () => {
    simularFetch(respuesta(200, CAJA_ABIERTA), respuesta(200, [STOCK[1]]))
    const vista = await montar()

    expect(vista.text()).toContain('Todo con stock.')
  })

  it('si falla el stock, la caja se muestra igual', async () => {
    simularFetch(respuesta(200, CAJA_ABIERTA), errorDeApi(500, 'error_interno'))
    const vista = await montar()

    expect(vista.text()).toContain('No se pudo cargar el stock.')
    expect(vista.text()).toContain('Abierta desde las 11:05')
  })

  it('tiene accesos directos a vender, caja y stock', async () => {
    simularFetch(respuesta(200, CAJA_ABIERTA), respuesta(200, []))
    const vista = await montar()

    const destinos = vista.findAllComponents(RouterLinkStub).map((l) => l.props('to'))
    expect(destinos).toEqual([{ name: 'vender' }, { name: 'caja' }, { name: 'stock' }])
  })

  it('si hay pedidos por cobrar, lo recuerda con un acceso a Vender', async () => {
    simularFetch(
      respuesta(200, CAJA_ABIERTA),
      respuesta(200, []),
      respuesta(200, [{ id: 1 }, { id: 2 }]),
    )
    const vista = await montar()

    const aviso = vista.get('.por-cobrar')
    expect(aviso.text()).toContain('Hay 2 pedidos por cobrar')
    expect(aviso.findComponent(RouterLinkStub).props('to')).toEqual({ name: 'vender' })
  })

  it('sin pedidos por cobrar, no dice nada', async () => {
    simularFetch(respuesta(200, CAJA_ABIERTA), respuesta(200, []), respuesta(200, []))
    const vista = await montar()

    expect(vista.find('.por-cobrar').exists()).toBe(false)
  })
})
