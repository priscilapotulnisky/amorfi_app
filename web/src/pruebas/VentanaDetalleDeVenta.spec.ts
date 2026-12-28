import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia, type Pinia } from 'pinia'

import { useImpresion } from '@/almacenes/impresion'

import VentanaDetalleDeVenta from '@/componentes/VentanaDetalleDeVenta.vue'
import type { Venta } from '@/servicios/ventas'
import { formatearPrecio } from '@/utilidades/formato'

import { errorDeApi, llamada, respuesta, simularFetch } from './ayudantes'

const VENTA: Venta = {
  id: 9,
  creada_en: '2026-12-26T23:35:00Z',
  usuario_id: 1,
  caja_id: 1,
  medio_de_precios: 'efectivo',
  subtotal: 25000,
  descuento_promos: 2500,
  descuento: 500,
  total: 22000,
  pagado_efectivo: 12000,
  pagado_transferencia: 10000,
  pagado_credito: 0,
  cliente: 'Juan',
  nota: 'sin aceitunas',
  anulada: false,
  anulada_en: null,
  anulada_por_id: null,
  items: [
    {
      id: 1,
      tipo: 'producto',
      producto_id: 1,
      segundo_producto_id: null,
      forma: 'piedra',
      nombre: 'Muzzarella',
      cantidad: 2,
      precio_unitario: 8000,
      subtotal: 16000,
    },
    {
      id: 2,
      tipo: 'producto',
      producto_id: 2,
      segundo_producto_id: null,
      forma: 'molde',
      nombre: 'Especial',
      cantidad: 1,
      precio_unitario: 9000,
      subtotal: 9000,
    },
  ],
  promos_aplicadas: [{ promo_id: 1, nombre: 'Promo 1', veces: 1, ahorro: 2500 }],
}

enableAutoUnmount(afterEach)

afterEach(() => {
  vi.unstubAllGlobals()
  vi.restoreAllMocks()
})

let pinia: Pinia

beforeEach(() => {
  pinia = createPinia()
  setActivePinia(pinia)
})

function montar(venta: Venta = VENTA, hayPedidoEnPantalla = false) {
  return mount(VentanaDetalleDeVenta, {
    props: { venta, hayPedidoEnPantalla },
    global: { plugins: [pinia] },
  })
}

function boton(vista: ReturnType<typeof montar>, texto: string) {
  return vista.findAll('button').find((b) => b.text() === texto)
}

describe('VentanaDetalleDeVenta', () => {
  it('muestra los ítems, las promos, el descuento, el pago, el cliente y la nota', () => {
    const vista = montar()
    const texto = vista.text()

    expect(vista.findAll('tbody tr')).toHaveLength(2)
    expect(texto).toContain('Muzzarella · Piedra')
    expect(texto).toContain('Especial · Molde')
    expect(texto).toContain(`${formatearPrecio(8000)} c/u`)
    expect(texto).toContain('Promo 1')
    expect(texto).toContain(`− ${formatearPrecio(500)}`)
    expect(texto).toContain(`Pagó en efectivo${formatearPrecio(12000)}`)
    expect(texto).toContain(`Pagó por Mercado Pago${formatearPrecio(10000)}`)
    expect(texto).toContain('Cliente: Juan')
    expect(texto).toContain('Nota: sin aceitunas')
  })

  it('anular pide confirmación antes de llamar a la API', async () => {
    const anulada = { ...VENTA, anulada: true, anulada_en: '2026-12-26T23:50:00Z' }
    const fetch = simularFetch(respuesta(200, anulada))
    const vista = montar()

    await boton(vista, 'Anular venta')!.trigger('click')
    expect(fetch).not.toHaveBeenCalled()
    expect(vista.text()).toContain('¿Anular esta venta')

    await boton(vista, 'Sí, anular')!.trigger('click')
    await flushPromises()

    const pedido = llamada(fetch, 0)
    expect([pedido.metodo, pedido.direccion]).toEqual(['POST', '/api/ventas/9/anular'])
    expect(vista.emitted('anulada')).toEqual([[anulada]])
  })

  it('corregir pide confirmación, la anula y avisa que es para corregirla', async () => {
    const anulada = { ...VENTA, anulada: true, anulada_en: '2026-12-26T23:50:00Z' }
    const fetch = simularFetch(respuesta(200, anulada))
    const vista = montar()

    await boton(vista, 'Corregir')!.trigger('click')
    expect(fetch).not.toHaveBeenCalled()
    expect(vista.text()).toContain('¿Corregir esta venta')

    await boton(vista, 'Sí, corregir')!.trigger('click')
    await flushPromises()

    expect(llamada(fetch, 0).direccion).toBe('/api/ventas/9/anular')
    expect(vista.emitted('corregida')).toEqual([[anulada]])
    expect(vista.emitted('anulada')).toBeUndefined()
  })

  it('imprime la comanda de la venta, agrupada con la carta que pide en el momento', async () => {
    vi.spyOn(window, 'print').mockImplementation(() => {})
    const pizza = { categoria: 'pizza', descripcion: null, activo: true }
    const fetch = simularFetch(
      respuesta(200, [
        {
          ...pizza,
          id: 1,
          nombre: 'Muzzarella',
          precio_efectivo: 8000,
          precio_transferencia: 8500,
        },
        { ...pizza, id: 2, nombre: 'Especial', precio_efectivo: 9000, precio_transferencia: 9500 },
      ]),
    )
    const vista = montar()

    await boton(vista, 'Imprimir comanda')!.trigger('click')
    await flushPromises()

    expect(llamada(fetch, 0).direccion).toBe('/api/productos')
    expect(window.print).toHaveBeenCalledTimes(1)
    const comanda = useImpresion().comanda!
    expect(comanda.titulo).toBe('VENTA #9')
    expect(comanda.grupos).toEqual([
      {
        titulo: 'PIZZAS',
        renglones: [
          { cantidad: 2, nombre: 'Muzzarella · Piedra' },
          { cantidad: 1, nombre: 'Especial · Molde' },
        ],
      },
    ])
  })

  it('si no puede pedir la carta, la comanda sale igual (todo en "Otros")', async () => {
    vi.spyOn(window, 'print').mockImplementation(() => {})
    simularFetch(errorDeApi(500, 'error_del_servidor'))
    const vista = montar()

    await boton(vista, 'Imprimir comanda')!.trigger('click')
    await flushPromises()

    expect(window.print).toHaveBeenCalledTimes(1)
    expect(useImpresion().comanda!.grupos.map((g) => g.titulo)).toEqual(['OTROS'])
  })

  it('con un pedido a medio armar en Vender, no deja corregir', () => {
    const vista = montar(VENTA, true)

    expect(boton(vista, 'Corregir')!.attributes('disabled')).toBeDefined()
    expect(vista.text()).toContain('primero guardá, cobrá o vaciá')
  })

  it('"Volver" cancela la anulación', async () => {
    const fetch = simularFetch()
    const vista = montar()

    await boton(vista, 'Anular venta')!.trigger('click')
    await boton(vista, 'Volver')!.trigger('click')

    expect(fetch).not.toHaveBeenCalled()
    expect(boton(vista, 'Anular venta')).toBeDefined()
  })

  it('si la caja ya se cerró, muestra el motivo', async () => {
    simularFetch(errorDeApi(409, 'caja_cerrada', 'La caja de esa venta ya se cerró.'))
    const vista = montar()

    await boton(vista, 'Anular venta')!.trigger('click')
    await boton(vista, 'Sí, anular')!.trigger('click')
    await flushPromises()

    expect(vista.text()).toContain('La caja de esa venta ya se cerró.')
    expect(vista.emitted('anulada')).toBeUndefined()
  })

  it('con crédito, dice cuánto se pagó con crédito y con qué precios', () => {
    const vista = montar({
      ...VENTA,
      medio_de_precios: 'credito',
      pagado_efectivo: 2000,
      pagado_transferencia: 0,
      pagado_credito: 20000,
    })

    expect(vista.text()).toContain(`Pagó con crédito${formatearPrecio(20000)}`)
    expect(vista.text()).toContain('Precios de crédito')
    expect(vista.text()).not.toContain('Pagó por Mercado Pago')
  })

  it('una venta anulada lo dice y no ofrece anularla', () => {
    const vista = montar({ ...VENTA, anulada: true, anulada_en: '2026-12-26T23:50:00Z' })

    expect(vista.text()).toContain('Anulada el')
    expect(boton(vista, 'Anular venta')).toBeUndefined()
    expect(boton(vista, 'Corregir')).toBeUndefined()
    expect(boton(vista, 'Imprimir comanda')).toBeUndefined()
  })
})
