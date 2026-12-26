import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia, type Pinia } from 'pinia'

import { usePedido } from '@/almacenes/pedido'
import VistaVender from '@/vistas/VistaVender.vue'

import { errorDeApi, respuesta } from './ayudantes'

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

const PRODUCTOS = [
  {
    id: 1,
    nombre: 'Muzzarella',
    descripcion: null,
    categoria: 'pizza',
    precio_efectivo: 8000,
    precio_transferencia: 8500,
    activo: true,
  },
  {
    id: 2,
    nombre: 'Carne',
    descripcion: null,
    categoria: 'empanada_comun',
    precio_efectivo: 2200,
    precio_transferencia: 2200,
    activo: true,
  },
  {
    id: 3,
    nombre: 'Pollo',
    descripcion: null,
    categoria: 'empanada_comun',
    precio_efectivo: 2200,
    precio_transferencia: 2200,
    activo: true,
  },
  {
    id: 4,
    nombre: 'Vieja',
    descripcion: null,
    categoria: 'pizza',
    precio_efectivo: 1000,
    precio_transferencia: 1000,
    activo: false,
  },
]

const STOCK = [
  { producto_id: 2, nombre: 'Carne', categoria: 'empanada_comun', cantidad: 2 },
  { producto_id: 3, nombre: 'Pollo', categoria: 'empanada_comun', cantidad: 0 },
]

const SIN_CAJA = () => errorDeApi(404, 'no_hay_caja_abierta', 'No hay ninguna caja abierta.')

/** Una cotización simple: el total que se indique, sin promos. */
function cotizacion(total: number) {
  return {
    medio_de_precios: 'efectivo',
    subtotal: total,
    descuento_promos: 0,
    descuento: 0,
    total,
    items: [],
    promos_aplicadas: [],
  }
}

type Respuestas = Record<string, Response | (() => Response) | Response[]>

/**
 * Simula la API según el método y la dirección (ej.: "GET /api/caja"). Con una lista,
 * cada llamada devuelve la siguiente. Los productos y el stock responden solos.
 */
function simularApi(respuestas: Respuestas = {}) {
  const todas: Respuestas = {
    'GET /api/productos': () => respuesta(200, PRODUCTOS),
    'GET /api/stock': () => respuesta(200, STOCK),
    ...respuestas,
  }
  const simulado = vi.fn<typeof fetch>(async (direccion, opciones) => {
    const clave = `${opciones?.method ?? 'GET'} ${direccion}`
    const r = todas[clave]
    if (Array.isArray(r)) return r.shift() ?? respuesta(500)
    if (typeof r === 'function') return r()
    return r ?? errorDeApi(500, 'error_del_servidor', `Sin respuesta simulada: ${clave}`)
  })
  vi.stubGlobal('fetch', simulado)
  return simulado
}

/** Las llamadas a una dirección, con su cuerpo. */
function llamadasA(simulado: ReturnType<typeof simularApi>, clave: string) {
  return simulado.mock.calls
    .filter(([direccion, opciones]) => `${opciones?.method ?? 'GET'} ${direccion}` === clave)
    .map(([, opciones]) => (opciones?.body ? JSON.parse(opciones.body as string) : undefined))
}

let pinia: Pinia

beforeEach(() => {
  pinia = createPinia()
  setActivePinia(pinia)
})

enableAutoUnmount(afterEach)

afterEach(() => {
  vi.unstubAllGlobals()
  vi.useRealTimers()
})

async function montar() {
  const vista = mount(VistaVender, { global: { plugins: [pinia] } })
  await flushPromises()
  return vista
}

type Vista = Awaited<ReturnType<typeof montar>>

/** Completa los dos montos del formulario de apertura y lo envía. */
async function abrirCon(vista: Vista, efectivo: string, transferencia: string) {
  const [campoEfectivo, campoTransferencia] = vista.findAll('input')
  await campoEfectivo!.setValue(efectivo)
  await campoTransferencia!.setValue(transferencia)
  await vista.get('form').trigger('submit')
  await flushPromises()
}

function botonDe(vista: Vista, nombre: string) {
  return vista.findAll('button.producto').find((b) => b.text().startsWith(nombre))!
}

describe('VistaVender: la caja', () => {
  it('con la caja abierta, muestra los productos', async () => {
    simularApi({ 'GET /api/caja': respuesta(200, CAJA) })
    const vista = await montar()

    expect(vista.text()).not.toContain('Abrir la caja')
    expect(vista.findAll('button.producto').map((b) => b.text())).toHaveLength(3)
  })

  it('sin caja, pide abrirla; al abrirla, muestra los productos', async () => {
    const fetch = simularApi({
      'GET /api/caja': SIN_CAJA(),
      'POST /api/caja': respuesta(201, CAJA),
    })
    const vista = await montar()
    expect(vista.text()).toContain('Abrir la caja')

    await abrirCon(vista, '15.000', '0')

    expect(llamadasA(fetch, 'POST /api/caja')).toEqual([
      { efectivo_inicial: 15000, transferencia_inicial: 0 },
    ])
    expect(vista.find('button.producto').exists()).toBe(true)
  })

  it('un monto mal escrito no se manda', async () => {
    const fetch = simularApi({ 'GET /api/caja': SIN_CAJA() })
    const vista = await montar()

    await abrirCon(vista, 'quince', '')

    expect(llamadasA(fetch, 'POST /api/caja')).toEqual([])
    expect(vista.text()).toContain('Un monto en pesos')
  })

  it('si otra persona la abrió recién, sigue con esa caja', async () => {
    simularApi({
      'GET /api/caja': [SIN_CAJA(), respuesta(200, CAJA)],
      'POST /api/caja': errorDeApi(409, 'caja_ya_abierta', 'Ya hay una caja abierta.'),
    })
    const vista = await montar()

    await abrirCon(vista, '0', '0')

    expect(vista.text()).not.toContain('Ya hay una caja abierta')
    expect(vista.find('button.producto').exists()).toBe(true)
  })

  it('si falla la carga, muestra el error y deja reintentar', async () => {
    simularApi({
      'GET /api/caja': [
        errorDeApi(500, 'error_del_servidor', 'Algo salió mal.'),
        respuesta(200, CAJA),
      ],
    })
    const vista = await montar()
    expect(vista.text()).toContain('Algo salió mal.')

    await vista
      .findAll('button')
      .find((b) => b.text() === 'Reintentar')!
      .trigger('click')
    await flushPromises()

    expect(vista.find('button.producto').exists()).toBe(true)
  })
})

describe('VistaVender: armar el pedido', () => {
  it('no ofrece los productos desactivados', async () => {
    simularApi({ 'GET /api/caja': respuesta(200, CAJA) })
    const vista = await montar()

    expect(vista.text()).not.toContain('Vieja')
  })

  it('muestra cuántos quedan y avisa lo que no tiene stock (sin apagarlo)', async () => {
    simularApi({ 'GET /api/caja': respuesta(200, CAJA) })
    const vista = await montar()

    expect(botonDe(vista, 'Carne').text()).toContain('Quedan 2')
    expect(botonDe(vista, 'Pollo').text()).toContain('Sin stock')
    expect(botonDe(vista, 'Pollo').attributes('disabled')).toBeUndefined()
    // Las pizzas no llevan stock: no dicen nada.
    expect(botonDe(vista, 'Muzzarella').text()).not.toContain('Quedan')
  })

  it('lo que se suma al pedido descuenta de lo que queda', async () => {
    simularApi({ 'GET /api/caja': respuesta(200, CAJA) })
    const vista = await montar()

    await botonDe(vista, 'Carne').trigger('click')
    expect(botonDe(vista, 'Carne').text()).toContain('Quedan 1')
    await botonDe(vista, 'Carne').trigger('click')

    expect(botonDe(vista, 'Carne').text()).toContain('Sin stock')
    expect(vista.text()).not.toContain('en el momento') // las 2 estaban en stock
  })

  it('más de lo que hay se puede pedir: avisa cuántas se arman en el momento', async () => {
    simularApi({ 'GET /api/caja': respuesta(200, CAJA) })
    const vista = await montar()

    for (let i = 0; i < 3; i++) await botonDe(vista, 'Carne').trigger('click')
    await vista.get('[aria-label="Sumar Carne"]').trigger('click')
    await botonDe(vista, 'Pollo').trigger('click')

    expect(usePedido().unidadesDe(2)).toBe(4)
    const avisos = vista.findAll('.linea__aviso').map((a) => a.text())
    expect(avisos).toEqual([
      'Sin stock: se arman 2 en el momento',
      'Sin stock: se arma 1 en el momento',
    ])
  })

  it('pide el total a la API un instante después del último cambio', async () => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })
    const fetch = simularApi({
      'GET /api/caja': respuesta(200, CAJA),
      'POST /api/ventas/cotizar': () => respuesta(200, cotizacion(16000)),
    })
    const vista = await montar()

    await botonDe(vista, 'Muzzarella').trigger('click')
    await botonDe(vista, 'Muzzarella').trigger('click')
    expect(vista.text()).toContain('Calculando…')

    vi.advanceTimersByTime(300)
    await flushPromises()

    // Dos clics seguidos: un solo pedido, con el pedido completo.
    expect(llamadasA(fetch, 'POST /api/ventas/cotizar')).toEqual([
      {
        medio_de_precios: 'efectivo',
        items: [{ tipo: 'producto', producto_id: 1, cantidad: 2 }],
        descuento: 0,
      },
    ])
    expect(vista.get('.totales__fila--total').text()).toContain('16.000')
  })

  it('cambiar el medio vuelve a pedir el total con esos precios', async () => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })
    const fetch = simularApi({
      'GET /api/caja': respuesta(200, CAJA),
      'POST /api/ventas/cotizar': [
        respuesta(200, cotizacion(8000)),
        respuesta(200, cotizacion(8500)),
      ],
    })
    const vista = await montar()
    await botonDe(vista, 'Muzzarella').trigger('click')
    vi.advanceTimersByTime(300)
    await flushPromises()

    await vista
      .findAll('[role=radio]')
      .find((b) => b.text() === 'Transferencia')!
      .trigger('click')
    vi.advanceTimersByTime(300)
    await flushPromises()

    expect(llamadasA(fetch, 'POST /api/ventas/cotizar')[1].medio_de_precios).toBe('transferencia')
    expect(vista.get('.totales__fila--total').text()).toContain('8.500')
  })

  it('el miti miti y el ítem libre van en el pedido a la API', async () => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })
    const fetch = simularApi({
      'GET /api/caja': respuesta(200, CAJA),
      'POST /api/ventas/cotizar': () => respuesta(200, cotizacion(9000)),
    })
    const vista = await montar()

    const boton = (texto: string) => vista.findAll('button').find((b) => b.text() === texto)!
    await boton('Ítem libre').trigger('click')
    const [nombre, precio] = vista.get('dialog').findAll('input')
    await nombre!.setValue('Baño')
    await precio!.setValue('500')
    await vista.get('dialog form').trigger('submit')
    expect(vista.find('dialog').exists()).toBe(false)

    // Solo hay una pizza activa (Muzzarella): el miti miti necesita dos distintas, así
    // que acá se prueba que la ventana se abre y ofrece las pizzas activas.
    await boton('Miti miti').trigger('click')
    expect(
      vista
        .get('dialog select')
        .findAll('option:not([disabled])')
        .map((o) => o.text()),
    ).toEqual(['Muzzarella'])
    await boton('Cancelar').trigger('click')

    vi.advanceTimersByTime(300)
    await flushPromises()

    expect(llamadasA(fetch, 'POST /api/ventas/cotizar')[0].items).toEqual([
      { tipo: 'libre', nombre: 'Baño', precio: 500, cantidad: 1 },
    ])
    expect(vista.text()).toContain('Baño')
  })

  it('si la API no puede calcular el total, lo dice', async () => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })
    simularApi({
      'GET /api/caja': respuesta(200, CAJA),
      'POST /api/ventas/cotizar': errorDeApi(
        400,
        'producto_no_disponible',
        'El producto ya no está.',
      ),
    })
    const vista = await montar()

    await botonDe(vista, 'Muzzarella').trigger('click')
    vi.advanceTimersByTime(300)
    await flushPromises()

    expect(vista.text()).toContain('El producto ya no está.')
  })
})
