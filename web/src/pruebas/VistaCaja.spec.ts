import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia, type Pinia } from 'pinia'

import { useImpresion } from '@/almacenes/impresion'

import { formatearFechaYHora, formatearHora, formatearPrecio } from '@/utilidades/formato'
import VistaCaja from '@/vistas/VistaCaja.vue'

import { errorDeApi, llamada, respuesta, simularFetch } from './ayudantes'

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

let pinia: Pinia

beforeEach(() => {
  pinia = createPinia()
  setActivePinia(pinia)
})

enableAutoUnmount(afterEach)

afterEach(() => {
  vi.unstubAllGlobals()
})

async function montar() {
  const vista = mount(VistaCaja, { global: { plugins: [pinia] } })
  await flushPromises()
  return vista
}

describe('formato de fechas', () => {
  it('muestra la hora de Argentina', () => {
    expect(formatearHora('2026-12-26T23:35:00Z')).toBe('20:35')
    expect(formatearFechaYHora('2026-12-26T23:35:00Z')).toContain('20:35')
  })
})

describe('VistaCaja', () => {
  it('muestra los números de la caja abierta y cuánto debería haber', async () => {
    simularFetch(respuesta(200, CAJA_ABIERTA))
    const vista = await montar()

    const filas = vista.findAll('tr').map((f) => f.findAll('th, td').map((c) => c.text()))
    expect(filas).toEqual([
      ['Concepto', 'Efectivo', 'Mercado Pago'],
      ['Inicial', formatearPrecio(10000), formatearPrecio(5000)],
      ['Ventas', `+ ${formatearPrecio(30000)}`, `+ ${formatearPrecio(20000)}`],
      ['Gastos', `− ${formatearPrecio(4000)}`, `− ${formatearPrecio(0)}`],
      ['Debería haber', formatearPrecio(36000), formatearPrecio(25000)],
    ])
    expect(vista.text()).toContain('3 ventas')
    expect(vista.text()).toContain('desde')
    expect(vista.text()).toContain('11:05')
  })

  it('lo cobrado con crédito va sumado en Mercado Pago, y se aclara cuánto fue', async () => {
    simularFetch(
      respuesta(200, {
        ...CAJA_ABIERTA,
        ventas_credito: 11000,
        total_vendido: 61000,
        transferencia_esperada: 36000,
      }),
    )
    const vista = await montar()

    const ventas = vista
      .findAll('tr')
      .find((f) => f.text().startsWith('Ventas'))!
      .findAll('td')
      .map((c) => c.text())
    expect(ventas).toEqual([`+ ${formatearPrecio(30000)}`, `+ ${formatearPrecio(31000)}`])
    expect(vista.text()).toContain(
      `Mercado Pago incluye ${formatearPrecio(11000)} cobrados con crédito.`,
    )
  })

  it('sin caja abierta, deja abrirla', async () => {
    simularFetch(errorDeApi(404, 'no_hay_caja_abierta'), respuesta(201, CAJA_ABIERTA))
    const vista = await montar()
    expect(vista.text()).toContain('Abrir la caja')

    const [efectivo, transferencia] = vista.findAll('input')
    await efectivo!.setValue('10000')
    await transferencia!.setValue('5000')
    await vista.get('form').trigger('submit')
    await flushPromises()

    expect(vista.text()).toContain('Caja abierta')
  })

  it('si falla, muestra el error y deja reintentar', async () => {
    simularFetch(
      errorDeApi(500, 'error_del_servidor', 'Algo salió mal.'),
      respuesta(200, CAJA_ABIERTA),
    )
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

describe('VistaCaja: gastos', () => {
  const HIELO = {
    id: 5,
    caja_id: 1,
    creado_en: '2026-12-26T15:30:00Z', // 12:30 en Argentina
    usuario_id: 1,
    descripcion: 'Hielo',
    monto: 4000,
    medio: 'efectivo',
    anulado: false,
    anulado_en: null,
    anulado_por_id: null,
  }
  const CON_HIELO = { ...CAJA_ABIERTA, gastos: [HIELO] }

  type Vista = Awaited<ReturnType<typeof montar>>

  function boton(vista: Vista, texto: string) {
    return vista.findAll('button').find((b) => b.text() === texto)!
  }

  it('lista los gastos con su hora, su medio y su monto', async () => {
    simularFetch(respuesta(200, CON_HIELO))
    const vista = await montar()

    const gasto = vista.get('.gasto')
    expect(gasto.text()).toContain('12:30')
    expect(gasto.text()).toContain('Hielo')
    expect(gasto.text()).toContain('Efectivo')
    expect(gasto.text()).toContain(formatearPrecio(4000))
  })

  it('sin gastos, lo dice', async () => {
    simularFetch(respuesta(200, CAJA_ABIERTA))
    const vista = await montar()

    expect(vista.text()).toContain('No hay gastos.')
  })

  it('cargar un gasto lo manda a la API y actualiza los números', async () => {
    const fetch = simularFetch(
      respuesta(200, CAJA_ABIERTA),
      respuesta(201, { ...HIELO, descripcion: 'Verdulería', medio: 'transferencia' }),
      respuesta(200, { ...CAJA_ABIERTA, transferencia_esperada: 22000 }),
    )
    const vista = await montar()

    await boton(vista, 'Cargar gasto').trigger('click')
    const [descripcion, monto] = vista.get('dialog').findAll('input:not([type=radio])')
    await descripcion!.setValue('Verdulería')
    await monto!.setValue('3.000')
    await vista.get('dialog input[value=transferencia]').setValue(true)
    await vista.get('dialog form').trigger('submit')
    await flushPromises()

    expect(llamada(fetch, 1).cuerpo).toEqual({
      descripcion: 'Verdulería',
      monto: 3000,
      medio: 'transferencia',
    })
    expect(vista.find('dialog').exists()).toBe(false)
    expect(vista.get('tfoot').text()).toContain(formatearPrecio(22000))
  })

  it('un gasto sin descripción o con un monto mal escrito no se manda', async () => {
    const fetch = simularFetch(respuesta(200, CAJA_ABIERTA))
    const vista = await montar()

    await boton(vista, 'Cargar gasto').trigger('click')
    await vista.get('dialog form').trigger('submit')

    expect(fetch).toHaveBeenCalledTimes(1)
    expect(vista.text()).toContain('Escribí en qué se gastó.')
    expect(vista.text()).toContain('Un monto en pesos')
  })

  it('anular pide confirmación y después lo marca como anulado', async () => {
    const anulado = {
      ...HIELO,
      anulado: true,
      anulado_en: '2026-12-26T16:00:00Z',
      anulado_por_id: 1,
    }
    const fetch = simularFetch(
      respuesta(200, CON_HIELO),
      respuesta(200, anulado),
      respuesta(200, { ...CAJA_ABIERTA, gastos: [anulado] }),
    )
    const vista = await montar()

    await vista.get('[aria-label="Anular gasto Hielo"]').trigger('click')
    expect(vista.get('dialog').text()).toContain('¿Anular Hielo')
    expect(fetch).toHaveBeenCalledTimes(1) // todavía no se anuló nada

    await vista
      .get('dialog')
      .findAll('button')
      .find((b) => b.text() === 'Anular gasto')!
      .trigger('click')
    await flushPromises()

    const pedido = llamada(fetch, 1)
    expect([pedido.metodo, pedido.direccion]).toEqual(['POST', '/api/gastos/5/anular'])
    expect(vista.get('.gasto').classes()).toContain('gasto--anulado')
    expect(vista.get('.gasto').text()).toContain('Anulado')
    expect(vista.find('[aria-label="Anular gasto Hielo"]').exists()).toBe(false)
  })

  it('si la anulación falla, lo dice sin cerrar la ventana', async () => {
    simularFetch(respuesta(200, CON_HIELO), errorDeApi(409, 'caja_cerrada', 'La caja ya se cerró.'))
    const vista = await montar()

    await vista.get('[aria-label="Anular gasto Hielo"]').trigger('click')
    await vista
      .get('dialog')
      .findAll('button')
      .find((b) => b.text() === 'Anular gasto')!
      .trigger('click')
    await flushPromises()

    expect(vista.get('dialog').text()).toContain('La caja ya se cerró.')
  })
})

describe('VistaCaja: ingresos', () => {
  const CAMBIO = {
    id: 8,
    caja_id: 1,
    creado_en: '2026-12-26T17:00:00Z', // 14:00 en Argentina
    usuario_id: 1,
    descripcion: 'Cambio que trajo Juan',
    monto: 5000,
    medio: 'efectivo',
    anulado: false,
    anulado_en: null,
    anulado_por_id: null,
  }
  const CON_CAMBIO = {
    ...CAJA_ABIERTA,
    ingresos: [CAMBIO],
    ingresos_efectivo: 5000,
    efectivo_esperado: CAJA_ABIERTA.efectivo_esperado + 5000,
  }

  type Vista = Awaited<ReturnType<typeof montar>>

  function boton(vista: Vista, texto: string) {
    return vista.findAll('button').find((b) => b.text() === texto)!
  }

  it('sin ingresos, lo dice y el resumen no muestra la fila', async () => {
    simularFetch(respuesta(200, CAJA_ABIERTA))
    const vista = await montar()

    expect(vista.text()).toContain('No hay ingresos.')
    expect(vista.get('tbody').text()).not.toContain('Ingresos')
  })

  it('lista los ingresos y el resumen los suma en su fila', async () => {
    simularFetch(respuesta(200, CON_CAMBIO))
    const vista = await montar()

    const ingreso = vista.get('[aria-labelledby=titulo-ingresos] .gasto')
    expect(ingreso.text()).toContain('14:00')
    expect(ingreso.text()).toContain('Cambio que trajo Juan')
    expect(ingreso.text()).toContain(formatearPrecio(5000))
    const fila = vista.findAll('tbody tr').find((f) => f.text().startsWith('Ingresos'))!
    expect(fila.text()).toContain(`+ ${formatearPrecio(5000)}`)
  })

  it('cargar un ingreso lo manda a la API y actualiza los números', async () => {
    const fetch = simularFetch(
      respuesta(200, CAJA_ABIERTA),
      respuesta(201, CAMBIO),
      respuesta(200, CON_CAMBIO),
    )
    const vista = await montar()

    await boton(vista, 'Cargar ingreso').trigger('click')
    const ventana = vista.get('dialog')
    expect(ventana.text()).toContain('Cargar ingreso')
    const [descripcion, monto] = ventana.findAll('input:not([type=radio])')
    await descripcion!.setValue('Cambio que trajo Juan')
    await monto!.setValue('5.000')
    await ventana.get('form').trigger('submit')
    await flushPromises()

    const pedido = llamada(fetch, 1)
    expect([pedido.metodo, pedido.direccion]).toEqual(['POST', '/api/ingresos'])
    expect(pedido.cuerpo).toEqual({
      descripcion: 'Cambio que trajo Juan',
      monto: 5000,
      medio: 'efectivo',
    })
    expect(vista.find('dialog').exists()).toBe(false)
    expect(vista.get('tfoot').text()).toContain(formatearPrecio(CON_CAMBIO.efectivo_esperado))
  })

  it('sin descripción no se manda, y lo pide con su texto', async () => {
    const fetch = simularFetch(respuesta(200, CAJA_ABIERTA))
    const vista = await montar()

    await boton(vista, 'Cargar ingreso').trigger('click')
    await vista.get('dialog form').trigger('submit')

    expect(fetch).toHaveBeenCalledTimes(1)
    expect(vista.text()).toContain('Escribí de dónde viene la plata.')
  })

  it('anular un ingreso pide confirmación y usa su ruta', async () => {
    const anulado = {
      ...CAMBIO,
      anulado: true,
      anulado_en: '2026-12-26T18:00:00Z',
      anulado_por_id: 1,
    }
    const fetch = simularFetch(
      respuesta(200, CON_CAMBIO),
      respuesta(200, anulado),
      respuesta(200, { ...CAJA_ABIERTA, ingresos: [anulado] }),
    )
    const vista = await montar()

    await vista.get('[aria-label="Anular ingreso Cambio que trajo Juan"]').trigger('click')
    const ventana = vista.get('dialog')
    expect(ventana.text()).toContain('¿Anular Cambio que trajo Juan')
    await ventana
      .findAll('button')
      .find((b) => b.text() === 'Anular ingreso')!
      .trigger('click')
    await flushPromises()

    const pedido = llamada(fetch, 1)
    expect([pedido.metodo, pedido.direccion]).toEqual(['POST', '/api/ingresos/8/anular'])
    expect(vista.get('[aria-labelledby=titulo-ingresos] .gasto').text()).toContain('Anulado')
  })
})

describe('VistaCaja: cerrar', () => {
  const CERRADA = {
    ...CAJA_ABIERTA,
    abierta: false,
    cerrada_en: '2026-12-27T01:30:00Z', // 22:30 en Argentina
    cerrada_por_id: 1,
  }

  type Vista = Awaited<ReturnType<typeof montar>>

  function boton(vista: Vista, texto: string, dentro = 'body') {
    const lugar = dentro === 'body' ? vista : vista.get(dentro)
    return lugar.findAll('button').find((b) => b.text() === texto)!
  }

  it('pide confirmación mostrando los números al día', async () => {
    const fetch = simularFetch(
      respuesta(200, CAJA_ABIERTA),
      respuesta(200, { ...CAJA_ABIERTA, efectivo_esperado: 40000 }),
      respuesta(200, []),
    )
    const vista = await montar()

    await boton(vista, 'Cerrar caja').trigger('click')
    await flushPromises()

    expect(fetch).toHaveBeenCalledTimes(3) // la caja y los pedidos al día; todavía no la cerró
    const ventana = vista.get('dialog')
    expect(ventana.text()).toContain(formatearPrecio(40000))
    expect(ventana.text()).toContain('ya no se pueden anular')
  })

  it('al confirmar, la cierra y muestra la foto del cierre', async () => {
    const fetch = simularFetch(
      respuesta(200, CAJA_ABIERTA),
      respuesta(200, CAJA_ABIERTA),
      respuesta(200, []),
      respuesta(200, CERRADA),
    )
    const vista = await montar()

    await boton(vista, 'Cerrar caja').trigger('click')
    await flushPromises()
    await boton(vista, 'Cerrar caja', 'dialog').trigger('click')
    await flushPromises()

    const pedido = llamada(fetch, 3)
    expect([pedido.metodo, pedido.direccion]).toEqual(['POST', '/api/caja/cerrar'])
    expect(vista.find('dialog').exists()).toBe(false)
    expect(vista.text()).toContain('Caja cerrada a las 22:30.')
    expect(vista.get('tfoot').text()).toContain('Al cerrar había')
    expect(vista.find('.gastos').exists()).toBe(false)
  })

  it('después del cierre, deja abrir otra caja', async () => {
    simularFetch(
      respuesta(200, CAJA_ABIERTA),
      respuesta(200, CAJA_ABIERTA),
      respuesta(200, []),
      respuesta(200, CERRADA),
      respuesta(201, { ...CAJA_ABIERTA, id: 2 }),
    )
    const vista = await montar()
    await boton(vista, 'Cerrar caja').trigger('click')
    await flushPromises()
    await boton(vista, 'Cerrar caja', 'dialog').trigger('click')
    await flushPromises()

    await boton(vista, 'Abrir otra caja').trigger('click')
    const [efectivo, transferencia] = vista.findAll('form input')
    await efectivo!.setValue('10000')
    await transferencia!.setValue('0')
    await vista.get('form').trigger('submit')
    await flushPromises()

    expect(vista.text()).toContain('Caja abierta')
    expect(vista.text()).not.toContain('Caja cerrada a las')
  })

  it('si quedan pedidos sin cobrar, lo avisa (y deja cerrar igual)', async () => {
    simularFetch(
      respuesta(200, CAJA_ABIERTA),
      respuesta(200, CAJA_ABIERTA),
      respuesta(200, [{ id: 1 }, { id: 2 }]),
    )
    const vista = await montar()

    await boton(vista, 'Cerrar caja').trigger('click')
    await flushPromises()

    const ventana = vista.get('dialog')
    expect(ventana.text()).toContain('Quedan 2 pedidos sin cobrar.')
    expect(boton(vista, 'Cerrar caja', 'dialog').attributes('disabled')).toBeUndefined()
  })

  it('sin pedidos pendientes (o si no se pudo saber), no avisa nada', async () => {
    simularFetch(
      respuesta(200, CAJA_ABIERTA),
      respuesta(200, CAJA_ABIERTA),
      errorDeApi(500, 'error_del_servidor'),
    )
    const vista = await montar()

    await boton(vista, 'Cerrar caja').trigger('click')
    await flushPromises()

    expect(vista.get('dialog').text()).not.toContain('sin cobrar')
  })

  it('si el cierre falla, lo dice y la caja sigue abierta', async () => {
    simularFetch(
      respuesta(200, CAJA_ABIERTA),
      respuesta(200, CAJA_ABIERTA),
      respuesta(200, []),
      errorDeApi(409, 'no_hay_caja_abierta', 'No hay ninguna caja abierta.'),
    )
    const vista = await montar()

    await boton(vista, 'Cerrar caja').trigger('click')
    await flushPromises()
    await boton(vista, 'Cerrar caja', 'dialog').trigger('click')
    await flushPromises()

    expect(vista.get('dialog').text()).toContain('No hay ninguna caja abierta.')
  })
})

describe('VistaCaja: imprimir', () => {
  const CERRADA = {
    ...CAJA_ABIERTA,
    abierta: false,
    cerrada_en: '2026-12-27T01:30:00Z',
    cerrada_por_id: 1,
  }

  type Vista = Awaited<ReturnType<typeof montar>>

  function boton(vista: Vista, texto: string, dentro = 'body') {
    const lugar = dentro === 'body' ? vista : vista.get(dentro)
    return lugar.findAll('button').find((b) => b.text() === texto)!
  }

  beforeEach(() => {
    vi.spyOn(window, 'print').mockImplementation(() => {})
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('"Imprimir resumen" imprime la caja abierta con los números al día', async () => {
    const alDia = { ...CAJA_ABIERTA, efectivo_esperado: 40000 }
    const fetch = simularFetch(respuesta(200, CAJA_ABIERTA), respuesta(200, alDia))
    const vista = await montar()

    await boton(vista, 'Imprimir resumen').trigger('click')
    await flushPromises()

    expect(llamada(fetch, 1).direccion).toBe('/api/caja')
    expect(window.print).toHaveBeenCalledTimes(1)
    expect(useImpresion().ticket).toEqual({ tipo: 'caja', caja: alDia })
  })

  it('después de cerrar, "Imprimir cierre" imprime la foto del cierre', async () => {
    simularFetch(
      respuesta(200, CAJA_ABIERTA),
      respuesta(200, CAJA_ABIERTA),
      respuesta(200, []),
      respuesta(200, CERRADA),
    )
    const vista = await montar()
    await boton(vista, 'Cerrar caja').trigger('click')
    await flushPromises()
    await boton(vista, 'Cerrar caja', 'dialog').trigger('click')
    await flushPromises()

    await boton(vista, 'Imprimir cierre').trigger('click')
    await flushPromises()

    expect(window.print).toHaveBeenCalledTimes(1)
    expect(useImpresion().ticket).toEqual({ tipo: 'caja', caja: CERRADA })
  })
})
