import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia, type Pinia } from 'pinia'
import { routerKey } from 'vue-router'

import { useImpresion } from '@/almacenes/impresion'
import { usePedido } from '@/almacenes/pedido'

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
    pagado_credito: 0,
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
        forma: null,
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

let pinia: Pinia
// "Corregir" lleva a Vender: alcanza con ver a dónde se pidió ir.
let router: { push: ReturnType<typeof vi.fn<(destino: unknown) => Promise<void>>> }

beforeEach(() => {
  pinia = createPinia()
  setActivePinia(pinia)
  router = { push: vi.fn<(destino: unknown) => Promise<void>>() }
})

enableAutoUnmount(afterEach)

afterEach(() => {
  vi.unstubAllGlobals()
})

async function montar() {
  const vista = mount(VistaHistorial, {
    global: { plugins: [pinia], provide: { [routerKey as symbol]: router } },
  })
  await flushPromises()
  return vista
}

describe('VistaHistorial', () => {
  it('pide las ventas de hoy y las muestra', async () => {
    const fetch = simularFetch(respuesta(200, pagina([venta(1, { cliente: 'Juan' }), venta(2)])))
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
    // Numeradas en el orden en que llegan, la primera arriba.
    expect(vista.findAll('.venta__numero').map((n) => n.text())).toEqual(['1', '2'])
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
      respuesta(200, pagina([venta(1), venta(2)], 3)),
      respuesta(200, pagina([venta(3)], 3, 2)),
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
    // La numeración sigue en la página siguiente.
    expect(vista.findAll('.venta__numero').map((n) => n.text())).toEqual(['1', '2', '3'])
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

  it('"Corregir" la anula y la lleva a Vender', async () => {
    const anulada = venta(1, { anulada: true, anulada_en: '2026-12-26T23:50:00Z' })
    simularFetch(respuesta(200, pagina([venta(1)])), respuesta(200, anulada))
    const vista = await montar()

    await vista.get('button.venta').trigger('click')
    const enLaVentana = (texto: string) =>
      vista
        .get('dialog')
        .findAll('button')
        .find((b) => b.text() === texto)!
    await enLaVentana('Corregir').trigger('click')
    await enLaVentana('Sí, corregir').trigger('click')
    await flushPromises()

    expect(usePedido().ventaACorregir).toEqual(anulada)
    expect(router.push).toHaveBeenCalledWith({ name: 'vender' })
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

describe('VistaHistorial: cajas', () => {
  const CAJA = {
    id: 4,
    abierta: false,
    abierta_en: '2026-12-26T14:05:00Z', // 11:05 en Argentina
    abierta_por_id: 1,
    efectivo_inicial: 10000,
    transferencia_inicial: 0,
    cerrada_en: '2026-12-27T01:30:00Z', // 22:30 en Argentina
    cerrada_por_id: 1,
    cantidad_de_ventas: 2,
    ventas_efectivo: 32000,
    ventas_transferencia: 0,
    ventas_credito: 0,
    total_vendido: 32000,
    gastos_efectivo: 4000,
    gastos_transferencia: 0,
    ingresos_efectivo: 0,
    ingresos_transferencia: 0,
    ingresos: [],
    efectivo_esperado: 38000,
    transferencia_esperada: 0,
    gastos: [
      {
        id: 1,
        caja_id: 4,
        creado_en: '2026-12-26T15:30:00Z',
        usuario_id: 1,
        descripcion: 'Hielo',
        monto: 4000,
        medio: 'efectivo',
        anulado: false,
        anulado_en: null,
        anulado_por_id: null,
      },
    ],
  }

  type Vista = Awaited<ReturnType<typeof montar>>

  function boton(vista: Vista, texto: string) {
    return vista.findAll('button').find((b) => b.text() === texto)!
  }

  async function irACajas(vista: Vista) {
    await vista.get('[role=tab]#pestana-cajas').trigger('click')
    await flushPromises()
  }

  it('la pestaña Cajas lista las cajas con su horario y lo vendido', async () => {
    const fetch = simularFetch(
      respuesta(200, pagina([])),
      respuesta(200, { resultados: [CAJA], total: 1, pagina: 1, por_pagina: 20 }),
    )
    const vista = await montar()

    await irACajas(vista)

    expect(llamada(fetch, 1).direccion).toBe('/api/cajas?pagina=1&por_pagina=20')
    const fila = vista.get('button.caja')
    expect(fila.text()).toContain('11:05 a 22:30')
    expect(fila.text()).toContain('2 ventas')
    expect(fila.text()).toContain(formatearPrecio(32000))
  })

  it('al tocar una caja se ven sus números y sus gastos, sin poder anularlos', async () => {
    simularFetch(
      respuesta(200, pagina([])),
      respuesta(200, { resultados: [CAJA], total: 1, pagina: 1, por_pagina: 20 }),
    )
    const vista = await montar()
    await irACajas(vista)

    await vista.get('button.caja').trigger('click')

    const ventana = vista.get('dialog')
    expect(ventana.get('tfoot').text()).toContain('Al cerrar había')
    expect(ventana.text()).toContain('Hielo')
    expect(ventana.find('.gasto__anular').exists()).toBe(false)
  })

  it('si la caja tuvo ingresos, también se ven (sin poder anularlos)', async () => {
    const ingreso = {
      id: 3,
      caja_id: 1,
      creado_en: '2026-12-26T17:00:00Z',
      usuario_id: 1,
      descripcion: 'Cambio',
      monto: 5000,
      medio: 'efectivo',
      anulado: false,
      anulado_en: null,
      anulado_por_id: null,
    }
    simularFetch(
      respuesta(200, pagina([])),
      respuesta(200, {
        resultados: [{ ...CAJA, ingresos: [ingreso], ingresos_efectivo: 5000 }],
        total: 1,
        pagina: 1,
        por_pagina: 20,
      }),
    )
    const vista = await montar()
    await irACajas(vista)

    await vista.get('button.caja').trigger('click')

    const ventana = vista.get('dialog')
    expect(ventana.text()).toContain('Ingresos')
    expect(ventana.text()).toContain('Cambio')
    expect(ventana.find('.gasto__anular').exists()).toBe(false)
  })

  it('"Imprimir" manda el resumen de esa caja a la impresora de tickets', async () => {
    vi.spyOn(window, 'print').mockImplementation(() => {})
    simularFetch(
      respuesta(200, pagina([])),
      respuesta(200, { resultados: [CAJA], total: 1, pagina: 1, por_pagina: 20 }),
    )
    const vista = await montar()
    await irACajas(vista)
    await vista.get('button.caja').trigger('click')

    await boton(vista, 'Imprimir').trigger('click')
    await flushPromises()

    expect(window.print).toHaveBeenCalledTimes(1)
    expect(useImpresion().ticket).toEqual({ tipo: 'caja', caja: CAJA })
    vi.restoreAllMocks()
  })

  it('"Ver sus ventas" muestra las ventas de esa caja, y "Ver por día" vuelve', async () => {
    const fetch = simularFetch(
      respuesta(200, pagina([])),
      respuesta(200, { resultados: [CAJA], total: 1, pagina: 1, por_pagina: 20 }),
      respuesta(200, pagina([venta(1)])),
      respuesta(200, pagina([])),
    )
    const vista = await montar()
    await irACajas(vista)
    await vista.get('button.caja').trigger('click')

    await boton(vista, 'Ver sus ventas').trigger('click')
    await flushPromises()

    expect(llamada(fetch, 2).direccion).toBe('/api/ventas?caja_id=4&pagina=1&por_pagina=50')
    expect(vista.text()).toContain('Ventas de la caja abierta el')
    expect(vista.findAll('button.venta')).toHaveLength(1)

    await boton(vista, 'Ver por día').trigger('click')
    await flushPromises()

    expect(llamada(fetch, 3).direccion).toContain(`desde=${hoyEnArgentina()}`)
  })
})
