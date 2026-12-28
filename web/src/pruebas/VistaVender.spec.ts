import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia, type Pinia } from 'pinia'

import { useImpresion } from '@/almacenes/impresion'
import { usePedido } from '@/almacenes/pedido'
import VistaVender from '@/vistas/VistaVender.vue'

import { formatearPrecio } from '@/utilidades/formato'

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
  ventas_credito: 0,
  total_vendido: 0,
  gastos_efectivo: 0,
  gastos_transferencia: 0,
  ingresos_efectivo: 0,
  ingresos_transferencia: 0,
  ingresos: [],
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
    'GET /api/pedidos': () => respuesta(200, []),
    'GET /api/promos': () => respuesta(200, []),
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
  vi.restoreAllMocks()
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

/**
 * El botón que suma ese producto. Las pizzas tienen dos (Piedra y Molde): por defecto,
 * el de Piedra.
 */
function botonDe(vista: Vista, nombre: string, forma: 'Piedra' | 'Molde' = 'Piedra') {
  const producto = vista.findAll('.producto').find((p) => p.text().startsWith(nombre))!
  if (producto.element.tagName === 'BUTTON') return producto
  return producto.findAll('button').find((b) => b.text().startsWith(forma))!
}

describe('VistaVender: la caja', () => {
  it('con la caja abierta, muestra los productos', async () => {
    simularApi({ 'GET /api/caja': respuesta(200, CAJA) })
    const vista = await montar()

    expect(vista.text()).not.toContain('Abrir la caja')
    expect(vista.findAll('.producto')).toHaveLength(3)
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

  it('sin caja igual se arma el pedido y se guarda, pero no se cobra', async () => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })
    simularApi({
      'GET /api/caja': SIN_CAJA(),
      'POST /api/ventas/cotizar': () => respuesta(200, cotizacion(8000)),
    })
    const vista = await montar()

    await botonDe(vista, 'Muzzarella').trigger('click')
    vi.advanceTimersByTime(300)
    await flushPromises()

    const botones = vista.findAll('button')
    expect(botones.find((b) => b.text().startsWith('Cobrar'))!.attributes('disabled')).toBeDefined()
    expect(
      botones.find((b) => b.text() === 'Guardar sin cobrar')!.attributes('disabled'),
    ).toBeUndefined()
    expect(vista.text()).toContain('Para cobrar, primero abrí la caja.')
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

  it('cada pizza se suma a la piedra o al molde, en líneas separadas', async () => {
    simularApi({ 'GET /api/caja': respuesta(200, CAJA) })
    const vista = await montar()

    await botonDe(vista, 'Muzzarella', 'Piedra').trigger('click')
    await botonDe(vista, 'Muzzarella', 'Molde').trigger('click')
    await botonDe(vista, 'Muzzarella', 'Molde').trigger('click')

    expect(vista.findAll('.linea__nombre').map((l) => l.text())).toEqual([
      'Muzzarella · Piedra',
      'Muzzarella · Molde',
    ])
    // Cada botón muestra cuántas de esa forma hay en el pedido.
    expect(botonDe(vista, 'Muzzarella', 'Molde').text()).toBe('Molde 2')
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
        items: [{ tipo: 'producto', producto_id: 1, cantidad: 2, forma: 'piedra' }],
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

describe('VistaVender: cobrar', () => {
  const VENTA = {
    id: 7,
    creada_en: '2026-12-26T20:00:00Z',
    usuario_id: 1,
    caja_id: 1,
    medio_de_precios: 'efectivo',
    subtotal: 16000,
    descuento_promos: 0,
    descuento: 0,
    total: 16000,
    pagado_efectivo: 16000,
    pagado_transferencia: 0,
    pagado_credito: 0,
    cliente: null,
    nota: null,
    anulada: false,
    anulada_en: null,
    anulada_por_id: null,
    items: [],
    promos_aplicadas: [],
  }

  /** Abre la pantalla con caja, suma 2 muzzarellas y espera el total. */
  async function conUnPedido(respuestas: Respuestas = {}) {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })
    const fetch = simularApi({
      'GET /api/caja': respuesta(200, CAJA),
      'POST /api/ventas/cotizar': () => respuesta(200, cotizacion(16000)),
      ...respuestas,
    })
    const vista = await montar()
    await botonDe(vista, 'Muzzarella').trigger('click')
    await botonDe(vista, 'Muzzarella').trigger('click')
    await esperarElTotal()
    return { vista, fetch }
  }

  async function esperarElTotal() {
    vi.advanceTimersByTime(300)
    await flushPromises()
  }

  function botonCobrar(vista: Vista) {
    return vista.findAll('button').find((b) => b.text().startsWith('Cobrar'))!
  }

  async function cobrar(vista: Vista) {
    await vista.get('form.cobro').trigger('submit')
    await flushPromises()
  }

  it('el botón dice cuánto cobrar y se apaga mientras calcula', async () => {
    const { vista } = await conUnPedido()
    expect(botonCobrar(vista).text()).toBe(`Cobrar ${formatearPrecio(16000)}`)

    await botonDe(vista, 'Muzzarella').trigger('click')
    expect(botonCobrar(vista).attributes('disabled')).toBeDefined()
  })

  it('cobra todo con el medio elegido, avisa y deja el pedido vacío', async () => {
    const { vista, fetch } = await conUnPedido({ 'POST /api/ventas': respuesta(201, VENTA) })

    await cobrar(vista)

    expect(llamadasA(fetch, 'POST /api/ventas')).toEqual([
      {
        medio_de_precios: 'efectivo',
        items: [{ tipo: 'producto', producto_id: 1, cantidad: 2, forma: 'piedra' }],
        pagado_efectivo: 16000,
        pagado_transferencia: 0,
        pagado_credito: 0,
        descuento: 0,
        cliente: null,
        nota: null,
      },
    ])
    expect(vista.text()).toContain(`Venta registrada: ${formatearPrecio(16000)}`)
    expect(usePedido().vacio).toBe(true)
    // Después de vender se vuelve a pedir el stock (al cargar y después de la venta).
    expect(llamadasA(fetch, 'GET /api/stock')).toHaveLength(2)
  })

  it('después de cobrar, el aviso deja imprimir la comanda de la venta', async () => {
    vi.spyOn(window, 'print').mockImplementation(() => {})
    const { vista } = await conUnPedido({ 'POST /api/ventas': respuesta(201, VENTA) })
    await cobrar(vista)

    await vista
      .findAll('button')
      .find((b) => b.text() === 'Imprimir comanda')!
      .trigger('click')
    await flushPromises()

    expect(window.print).toHaveBeenCalledTimes(1)
    expect(useImpresion().comanda?.titulo).toBe('VENTA #7')
  })

  it('por transferencia, todo va a transferencia', async () => {
    const { vista, fetch } = await conUnPedido({ 'POST /api/ventas': respuesta(201, VENTA) })
    await vista
      .findAll('[role=radio]')
      .find((b) => b.text() === 'Transferencia')!
      .trigger('click')
    await esperarElTotal()

    await cobrar(vista)

    const [venta] = llamadasA(fetch, 'POST /api/ventas')
    expect([venta.pagado_efectivo, venta.pagado_transferencia]).toEqual([0, 16000])
  })

  async function elegirCredito(vista: Vista) {
    await vista
      .findAll('[role=radio]')
      .find((b) => b.text() === 'Crédito')!
      .trigger('click')
    await esperarElTotal()
  }

  it('con crédito, pide el total con esos precios y todo va con crédito', async () => {
    const { vista, fetch } = await conUnPedido({ 'POST /api/ventas': respuesta(201, VENTA) })
    // El botón muestra el precio de crédito: 8500 + 10%.
    await elegirCredito(vista)
    expect(botonDe(vista, 'Muzzarella').element.closest('.producto')!.textContent).toContain(
      formatearPrecio(9350),
    )

    await cobrar(vista)

    expect(llamadasA(fetch, 'POST /api/ventas/cotizar').at(-1).medio_de_precios).toBe('credito')
    const [venta] = llamadasA(fetch, 'POST /api/ventas')
    expect(venta.medio_de_precios).toBe('credito')
    expect([venta.pagado_efectivo, venta.pagado_transferencia, venta.pagado_credito]).toEqual([
      0, 0, 16000,
    ])
  })

  it('con crédito, dividir: efectivo y transferencia, y el resto con crédito', async () => {
    const { vista, fetch } = await conUnPedido({ 'POST /api/ventas': respuesta(201, VENTA) })
    await elegirCredito(vista)

    await vista.get('.cobro__interruptor input').setValue(true)
    const [, efectivo, transferencia] = vista.findAll('.cobro input[inputmode=numeric]')
    await efectivo!.setValue('10000')
    await transferencia!.setValue('2000')
    expect(vista.get('.cobro__resto').text()).toBe(`Con crédito: ${formatearPrecio(4000)}`)
    // El vuelto, sobre la parte en efectivo.
    await vista.get('.cobro__vuelto input').setValue('15000')
    expect(vista.get('.cobro__vuelto-monto').text()).toBe(`Vuelto: ${formatearPrecio(5000)}`)

    await cobrar(vista)

    const [venta] = llamadasA(fetch, 'POST /api/ventas')
    expect([venta.pagado_efectivo, venta.pagado_transferencia, venta.pagado_credito]).toEqual([
      10000, 2000, 4000,
    ])
  })

  it('con crédito, dividir: si no queda nada para el crédito, no deja cobrar', async () => {
    const { vista } = await conUnPedido()
    await elegirCredito(vista)

    await vista.get('.cobro__interruptor input').setValue(true)
    await vista.findAll('.cobro input[inputmode=numeric]')[1]!.setValue('16000')

    expect(vista.text()).toContain('el resto va con crédito')
    expect(botonCobrar(vista).attributes('disabled')).toBeDefined()
  })

  it('dividir el pago: lo que no va en efectivo va por transferencia', async () => {
    const { vista, fetch } = await conUnPedido({ 'POST /api/ventas': respuesta(201, VENTA) })

    await vista.get('.cobro__interruptor input').setValue(true)
    // El segundo campo numérico es el de efectivo (el primero es el descuento).
    await vista.findAll('.cobro input[inputmode=numeric]')[1]!.setValue('10.000')
    expect(vista.get('.cobro__resto').text()).toContain('6.000')

    await cobrar(vista)

    const [venta] = llamadasA(fetch, 'POST /api/ventas')
    expect([venta.pagado_efectivo, venta.pagado_transferencia]).toEqual([10000, 6000])
  })

  it('dividir el pago: más efectivo que el total no se puede cobrar', async () => {
    const { vista } = await conUnPedido()

    await vista.get('.cobro__interruptor input').setValue(true)
    await vista.findAll('.cobro input[inputmode=numeric]')[1]!.setValue('20000')

    expect(vista.text()).toContain(`hasta ${formatearPrecio(16000)}`)
    expect(botonCobrar(vista).attributes('disabled')).toBeDefined()
  })

  it('paga con: calcula el vuelto y lo repite en el aviso de la venta', async () => {
    const { vista, fetch } = await conUnPedido({ 'POST /api/ventas': respuesta(201, VENTA) })

    await vista.get('.cobro__vuelto input').setValue('20.000')
    expect(vista.get('.cobro__vuelto-monto').text()).toBe(`Vuelto: ${formatearPrecio(4000)}`)

    await cobrar(vista)

    // Lo cobrado no cambia: el vuelto solo se muestra.
    const [venta] = llamadasA(fetch, 'POST /api/ventas')
    expect(venta.pagado_efectivo).toBe(16000)
    expect(vista.text()).toContain(`Vuelto: ${formatearPrecio(4000)}`)
  })

  it('paga con: si da menos, dice cuánto falta y no deja cobrar', async () => {
    const { vista } = await conUnPedido()

    await vista.get('.cobro__vuelto input').setValue('10000')

    expect(vista.text()).toContain(`Faltan ${formatearPrecio(6000)}.`)
    expect(botonCobrar(vista).attributes('disabled')).toBeDefined()
  })

  it('paga con: al dividir, el vuelto es sobre la parte en efectivo', async () => {
    const { vista } = await conUnPedido()

    await vista.get('.cobro__interruptor input').setValue(true)
    await vista.findAll('.cobro input[inputmode=numeric]')[1]!.setValue('10000')
    await vista.get('.cobro__vuelto input').setValue('10000')

    expect(vista.get('.cobro__vuelto-monto').text()).toBe('Sin vuelto')
  })

  it('paga con: por transferencia no aparece', async () => {
    const { vista } = await conUnPedido()
    await vista
      .findAll('[role=radio]')
      .find((b) => b.text() === 'Transferencia')!
      .trigger('click')
    await esperarElTotal()

    expect(vista.find('.cobro__vuelto').exists()).toBe(false)
  })

  it('el descuento se manda al calcular el total y al vender, con cliente y nota', async () => {
    const { vista, fetch } = await conUnPedido({
      'POST /api/ventas/cotizar': [
        respuesta(200, cotizacion(16000)),
        respuesta(200, { ...cotizacion(15000), subtotal: 16000, descuento: 1000 }),
      ],
      'POST /api/ventas': respuesta(201, { ...VENTA, total: 15000, cliente: 'Juan' }),
    })

    const [descuento] = vista.findAll('.cobro input[inputmode=numeric]')
    await descuento!.setValue('1.000')
    await esperarElTotal()
    expect(llamadasA(fetch, 'POST /api/ventas/cotizar')[1].descuento).toBe(1000)
    expect(vista.get('.totales').text()).toContain('Descuento')

    const [cliente, nota] = vista.findAll('.cobro__extras input')
    await cliente!.setValue(' Juan ')
    await nota!.setValue('sin aceitunas')
    await cobrar(vista)

    const [venta] = llamadasA(fetch, 'POST /api/ventas')
    expect([venta.descuento, venta.pagado_efectivo, venta.cliente, venta.nota]).toEqual([
      1000,
      15000,
      'Juan',
      'sin aceitunas',
    ])
    expect(vista.text()).toContain(`Venta registrada: ${formatearPrecio(15000)} · Juan`)
  })

  it('un descuento mal escrito se marca y no deja cobrar', async () => {
    const { vista, fetch } = await conUnPedido()

    await vista.findAll('.cobro input[inputmode=numeric]')[0]!.setValue('diez')
    await esperarElTotal()

    expect(vista.text()).toContain('Un monto en pesos, sin centavos.')
    expect(botonCobrar(vista).attributes('disabled')).toBeDefined()
    expect(llamadasA(fetch, 'POST /api/ventas/cotizar')).toHaveLength(1)
  })

  it('si la API rechaza la venta, lo dice y el pedido sigue', async () => {
    const { vista } = await conUnPedido({
      'POST /api/ventas': errorDeApi(400, 'pago_invalido', 'Los pagos no suman el total.'),
    })

    await cobrar(vista)

    expect(vista.text()).toContain('Los pagos no suman el total.')
    expect(usePedido().unidadesDe(1)).toBe(2)
  })

  it('si se cerró la caja, pide abrirla de nuevo sin perder el pedido', async () => {
    const { vista } = await conUnPedido({
      'POST /api/ventas': errorDeApi(400, 'no_hay_caja_abierta', 'No hay ninguna caja abierta.'),
    })

    await cobrar(vista)

    expect(vista.text()).toContain('Abrir la caja')
    expect(usePedido().unidadesDe(1)).toBe(2)
  })

  describe('pedidos por cobrar', () => {
    const PEDIDO = {
      id: 5,
      creado_en: '2026-12-26T19:00:00Z',
      usuario_id: 1,
      cliente: 'Juan',
      nota: null,
      pendiente: true,
      cobrado_en: null,
      venta_id: null,
      cancelado_en: null,
      items: [
        {
          id: 1,
          tipo: 'producto' as const,
          producto_id: 1,
          segundo_producto_id: null,
          nombre: null,
          precio: null,
          forma: 'piedra' as const,
          cantidad: 1,
        },
      ],
    }
    const ITEMS = [{ tipo: 'producto', producto_id: 1, cantidad: 2, forma: 'piedra' }]

    function botonGuardar(vista: Vista) {
      return vista.findAll('button').find((b) => b.text().startsWith('Guardar'))!
    }

    /** Carga el pedido 5 (una muzzarella de Juan) y le suma otra. */
    async function conElPedidoGuardado(respuestas: Respuestas = {}) {
      usePedido().cargarPedido(PEDIDO, PRODUCTOS as never)
      vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })
      const fetch = simularApi({
        'GET /api/caja': respuesta(200, CAJA),
        'POST /api/ventas/cotizar': () => respuesta(200, cotizacion(16000)),
        ...respuestas,
      })
      const vista = await montar()
      await botonDe(vista, 'Muzzarella').trigger('click')
      await esperarElTotal()
      return { vista, fetch }
    }

    it('guardar sin cobrar lo anota, avisa y deja el pedido vacío', async () => {
      const { vista, fetch } = await conUnPedido({
        'POST /api/pedidos': respuesta(201, { ...PEDIDO, id: 8, cliente: 'Ana' }),
      })
      usePedido().cliente = ' Ana '

      await botonGuardar(vista).trigger('click')
      await flushPromises()

      expect(botonGuardar(vista)).toBeUndefined()
      expect(llamadasA(fetch, 'POST /api/pedidos')).toEqual([
        { items: ITEMS, cliente: 'Ana', nota: null },
      ])
      expect(llamadasA(fetch, 'POST /api/ventas')).toEqual([])
      expect(vista.text()).toContain('Pedido #8 guardado sin cobrar · Ana')
      expect(usePedido().vacio).toBe(true)
      expect(llamadasA(fetch, 'GET /api/stock')).toHaveLength(2)
    })

    it('después de guardar, el aviso deja imprimir la comanda del pedido', async () => {
      vi.spyOn(window, 'print').mockImplementation(() => {})
      const { vista } = await conUnPedido({ 'POST /api/pedidos': respuesta(201, PEDIDO) })
      await botonGuardar(vista).trigger('click')
      await flushPromises()

      await vista
        .findAll('button')
        .find((b) => b.text() === 'Imprimir comanda')!
        .trigger('click')
      await flushPromises()

      expect(window.print).toHaveBeenCalledTimes(1)
      const comanda = useImpresion().comanda!
      expect(comanda.titulo).toBe('PEDIDO #5')
      expect(comanda.grupos).toEqual([
        { titulo: 'PIZZAS', renglones: [{ cantidad: 1, nombre: 'Muzzarella · Piedra' }] },
      ])
    })

    it('si no se puede guardar, lo dice y el pedido sigue', async () => {
      const { vista } = await conUnPedido({
        'POST /api/pedidos': errorDeApi(400, 'producto_no_disponible', 'Ese producto no está.'),
      })

      await botonGuardar(vista).trigger('click')
      await flushPromises()

      expect(vista.text()).toContain('Ese producto no está.')
      expect(usePedido().unidadesDe(1)).toBe(2)
    })

    it('un pedido guardado muestra su número y "Guardar cambios" lo edita', async () => {
      const { vista, fetch } = await conElPedidoGuardado({
        'PUT /api/pedidos/5': respuesta(200, PEDIDO),
      })
      expect(vista.get('#titulo-del-pedido').text()).toBe('Pedido #5 · Juan')
      expect(botonGuardar(vista).text()).toBe('Guardar cambios')

      await botonGuardar(vista).trigger('click')
      await flushPromises()

      expect(llamadasA(fetch, 'PUT /api/pedidos/5')).toEqual([
        { items: ITEMS, cliente: 'Juan', nota: null },
      ])
      expect(llamadasA(fetch, 'POST /api/pedidos')).toEqual([])
      expect(usePedido().pedidoGuardado).toBeNull()
    })

    it('cobrar un pedido guardado: guarda los cambios y lo cobra', async () => {
      const { vista, fetch } = await conElPedidoGuardado({
        'PUT /api/pedidos/5': respuesta(200, PEDIDO),
        'POST /api/pedidos/5/cobrar': respuesta(201, { pedido: PEDIDO, venta: VENTA }),
      })

      await cobrar(vista)

      expect(llamadasA(fetch, 'PUT /api/pedidos/5')).toHaveLength(1)
      expect(llamadasA(fetch, 'POST /api/pedidos/5/cobrar')).toEqual([
        {
          medio_de_precios: 'efectivo',
          pagado_efectivo: 16000,
          pagado_transferencia: 0,
          pagado_credito: 0,
          descuento: 0,
        },
      ])
      expect(llamadasA(fetch, 'POST /api/ventas')).toEqual([])
      expect(vista.text()).toContain(`Venta registrada: ${formatearPrecio(16000)}`)
      expect(usePedido().pedidoGuardado).toBeNull()
    })

    it('"Dejarlo para después" lo saca de la pantalla sin tocarlo', async () => {
      const { vista, fetch } = await conElPedidoGuardado()

      await vista
        .findAll('button')
        .find((b) => b.text() === 'Dejarlo para después')!
        .trigger('click')

      expect(usePedido().vacio).toBe(true)
      expect(vista.get('#titulo-del-pedido').text()).toBe('Pedido')
      expect(llamadasA(fetch, 'PUT /api/pedidos/5')).toEqual([])
    })

    it('después de guardar, la lista de pedidos por cobrar se vuelve a pedir', async () => {
      const { vista, fetch } = await conUnPedido({
        'POST /api/pedidos': respuesta(201, PEDIDO),
        'GET /api/pedidos': [respuesta(200, []), respuesta(200, [PEDIDO])],
      })

      await botonGuardar(vista).trigger('click')
      await flushPromises()

      expect(llamadasA(fetch, 'GET /api/pedidos')).toHaveLength(2)
      expect(vista.get('.por-cobrar').text()).toContain('#5 · Juan')
    })
  })
})

describe('VistaVender: la lista de pedidos por cobrar', () => {
  const PEDIDO = {
    id: 5,
    creado_en: '2026-12-26T19:00:00Z',
    usuario_id: 1,
    cliente: 'Juan',
    nota: 'Pasa a las 21',
    pendiente: true,
    cobrado_en: null,
    venta_id: null,
    cancelado_en: null,
    items: [
      {
        id: 1,
        tipo: 'producto',
        producto_id: 1,
        segundo_producto_id: null,
        nombre: null,
        precio: null,
        forma: 'molde',
        cantidad: 2,
      },
      {
        id: 2,
        tipo: 'producto',
        producto_id: 4,
        segundo_producto_id: null,
        nombre: null,
        precio: null,
        forma: 'piedra',
        cantidad: 1,
      },
    ],
  }

  function botonCon(vista: Vista, texto: string) {
    return vista.findAll('button').find((b) => b.text() === texto)!
  }

  it('sin pedidos pendientes no se muestra', async () => {
    simularApi({ 'GET /api/caja': respuesta(200, CAJA) })
    const vista = await montar()

    expect(vista.find('.por-cobrar').exists()).toBe(false)
  })

  it('muestra cada pedido con lo que lleva (también lo desactivado)', async () => {
    simularApi({
      'GET /api/caja': respuesta(200, CAJA),
      'GET /api/pedidos': respuesta(200, [PEDIDO]),
    })
    const vista = await montar()

    const lista = vista.get('.por-cobrar').text()
    expect(lista).toContain('Por cobrar 1')
    expect(lista).toContain('#5 · Juan')
    expect(lista).toContain('2 Muzzarella · Molde, Vieja · Piedra')
    expect(lista).toContain('Pasa a las 21')
  })

  it('abrir lo carga en el pedido y avisa lo que quedó afuera', async () => {
    simularApi({
      'GET /api/caja': respuesta(200, CAJA),
      'GET /api/pedidos': respuesta(200, [PEDIDO]),
      'POST /api/ventas/cotizar': () => respuesta(200, cotizacion(16000)),
    })
    const vista = await montar()

    await botonCon(vista, 'Abrir').trigger('click')

    expect(usePedido().pedidoGuardado).toBe(5)
    expect(usePedido().unidadesDe(1, 'molde')).toBe(2)
    expect(vista.text()).toContain('Un ítem quedó afuera')
    expect(botonCon(vista, 'Abierto').attributes('disabled')).toBeDefined()
  })

  it('cada pedido se puede reimprimir', async () => {
    vi.spyOn(window, 'print').mockImplementation(() => {})
    simularApi({
      'GET /api/caja': respuesta(200, CAJA),
      'GET /api/pedidos': respuesta(200, [PEDIDO]),
    })
    const vista = await montar()

    await vista.get('[aria-label="Imprimir la comanda del pedido #5 · Juan"]').trigger('click')
    await flushPromises()

    expect(window.print).toHaveBeenCalledTimes(1)
    expect(useImpresion().comanda?.grupos).toEqual([
      {
        titulo: 'PIZZAS',
        renglones: [
          { cantidad: 2, nombre: 'Muzzarella · Molde' },
          { cantidad: 1, nombre: 'Vieja · Piedra' }, // desactivada, pero sale igual
        ],
      },
    ])
  })

  it('con algo armado en pantalla no deja abrir otro (para no perderlo)', async () => {
    simularApi({
      'GET /api/caja': respuesta(200, CAJA),
      'GET /api/pedidos': respuesta(200, [PEDIDO]),
      'POST /api/ventas/cotizar': () => respuesta(200, cotizacion(8000)),
    })
    const vista = await montar()

    await botonDe(vista, 'Muzzarella').trigger('click')

    expect(botonCon(vista, 'Abrir').attributes('disabled')).toBeDefined()
    expect(vista.text()).toContain('primero guardá, cobrá o vaciá')
  })

  it('cancelar pide confirmación, lo cancela y lo saca de la pantalla si estaba abierto', async () => {
    const fetch = simularApi({
      'GET /api/caja': respuesta(200, CAJA),
      'GET /api/pedidos': [respuesta(200, [PEDIDO]), respuesta(200, [])],
      'POST /api/pedidos/5/cancelar': respuesta(200, { ...PEDIDO, pendiente: false }),
      'POST /api/ventas/cotizar': () => respuesta(200, cotizacion(16000)),
    })
    const vista = await montar()
    await botonCon(vista, 'Abrir').trigger('click')

    await botonCon(vista, 'Cancelar').trigger('click')
    expect(llamadasA(fetch, 'POST /api/pedidos/5/cancelar')).toEqual([])
    await botonCon(vista, 'Cancelar el pedido').trigger('click')
    await flushPromises()

    expect(llamadasA(fetch, 'POST /api/pedidos/5/cancelar')).toHaveLength(1)
    expect(usePedido().pedidoGuardado).toBeNull()
    expect(vista.find('.por-cobrar').exists()).toBe(false)
  })
})

describe('VistaVender: corregir una venta', () => {
  it('pone en pantalla la venta que se está corrigiendo y lo recuerda', async () => {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })
    simularApi({
      'GET /api/caja': respuesta(200, CAJA),
      'POST /api/ventas/cotizar': () => respuesta(200, cotizacion(16500)),
    })
    usePedido().ventaACorregir = {
      id: 9,
      creada_en: '2026-12-26T23:35:00Z', // 20:35 en Argentina
      medio_de_precios: 'transferencia',
      total: 17000,
      descuento: 0,
      cliente: 'Juan',
      nota: null,
      items: [
        {
          id: 1,
          tipo: 'producto',
          producto_id: 1,
          segundo_producto_id: null,
          nombre: 'Muzzarella',
          forma: 'piedra',
          cantidad: 2,
          precio_unitario: 8500,
          subtotal: 17000,
        },
      ],
    } as never
    const vista = await montar()

    const pedido = usePedido()
    expect(pedido.ventaACorregir).toBeNull()
    expect(pedido.medio).toBe('transferencia')
    expect(pedido.unidadesDe(1, 'piedra')).toBe(2)
    expect(vista.text()).toContain(
      `Corrigiendo la venta de las 20:35 (${formatearPrecio(17000)}): ya quedó anulada.`,
    )
  })
})

describe('VistaVender: las promos', () => {
  function promo(id: number, nombre: string, componentes: unknown[], cambios = {}) {
    return {
      id,
      nombre,
      descripcion: `Lo que lleva la ${nombre}`,
      precio_efectivo: 19500,
      precio_transferencia: 20500,
      activo: true,
      componentes,
      ...cambios,
    }
  }
  const MUZZA = { producto_id: 1, categoria: null, cantidad: 1 }
  const PROMOS = [
    promo(7, 'Promo 7', [MUZZA, { producto_id: null, categoria: 'empanada_comun', cantidad: 2 }]),
    promo(3, 'Promo 3', [MUZZA, { producto_id: 4, categoria: null, cantidad: 1 }]), // Vieja: desactivada
    promo(5, 'Promo 5', [MUZZA], { activo: false }),
    promo(9, 'Docena', [{ producto_id: null, categoria: 'empanada_comun', cantidad: 12 }], {
      precio_transferencia: null,
    }),
  ]

  async function conPromos() {
    vi.useFakeTimers({ toFake: ['setTimeout', 'clearTimeout'] })
    const fetch = simularApi({
      'GET /api/caja': respuesta(200, CAJA),
      'GET /api/promos': respuesta(200, PROMOS),
      'POST /api/ventas/cotizar': () => respuesta(200, cotizacion(19500)),
    })
    return { vista: await montar(), fetch }
  }

  // Ordenadas por nombre, como en la carta: la Docena primero.
  const tarjetas = (vista: Vista) => vista.findAll('button.promo')
  const tarjeta = (vista: Vista, nombre: string) =>
    tarjetas(vista).find((t) => t.get('.producto__nombre').text() === nombre)!

  it('muestra las activas que se pueden armar, con lo que llevan y su precio', async () => {
    const { vista } = await conPromos()

    expect(tarjetas(vista).map((t) => t.get('.producto__nombre').text())).toEqual([
      'Docena',
      'Promo 7',
    ])
    expect(tarjeta(vista, 'Promo 7').text()).toContain('Lo que lleva la Promo 7')
    expect(tarjeta(vista, 'Promo 7').text()).toContain(formatearPrecio(19500))
  })

  it('con otro medio, el precio cambia (y la docena dice que es solo en efectivo)', async () => {
    const { vista } = await conPromos()

    await vista
      .findAll('[role=radio]')
      .find((b) => b.text() === 'Transferencia')!
      .trigger('click')

    expect(tarjeta(vista, 'Promo 7').text()).toContain(formatearPrecio(20500))
    expect(tarjeta(vista, 'Docena').text()).toContain('Solo en efectivo')
  })

  it('el buscador también filtra las promos', async () => {
    const { vista } = await conPromos()

    await vista.get('input[type=search]').setValue('docena')

    expect(tarjetas(vista).map((t) => t.get('.producto__nombre').text())).toEqual(['Docena'])
  })

  it('al tocar una se elige y suma lo que lleva al pedido', async () => {
    const { vista, fetch } = await conPromos()

    await tarjeta(vista, 'Promo 7').trigger('click')
    const ventana = vista.get('dialog')
    await ventana.get('input[value=molde]').setValue(true)
    await ventana.get('button[aria-label="Sumar Carne"]').trigger('click')
    await ventana.get('button[aria-label="Sumar Carne"]').trigger('click')
    await ventana.get('form').trigger('submit')
    vi.advanceTimersByTime(300)
    await flushPromises()

    expect(vista.find('dialog').exists()).toBe(false)
    expect(llamadasA(fetch, 'POST /api/ventas/cotizar').at(-1).items).toEqual([
      { tipo: 'producto', producto_id: 1, cantidad: 1, forma: 'molde' },
      { tipo: 'producto', producto_id: 2, cantidad: 2 },
    ])
  })
})
