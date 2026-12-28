import { afterEach, describe, expect, it, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'

import VistaStock from '@/vistas/VistaStock.vue'

import { errorDeApi, llamada, respuesta, simularFetch } from './ayudantes'

// La respuesta de las salidas de hoy cuando no hubo ninguna.
const sinSalidas = () => respuesta(200, [])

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
    simularFetch(respuesta(200, STOCK), sinSalidas())
    const vista = await montar()

    expect(vista.findAll('.stock__subtitulo').map((t) => t.text())).toEqual([
      'Empanadas comunes',
      'Postres',
      'Salidas de hoy',
    ])
    expect(fila(vista, 'Pollo').get('.fila__cantidad').text()).toBe('12')
  })

  it('marca lo que queda poco y lo que no hay', async () => {
    simularFetch(respuesta(200, STOCK), sinSalidas())
    const vista = await montar()

    expect(fila(vista, 'Pollo').classes()).toContain('fila--bien')
    expect(fila(vista, 'Carne').text()).toContain('Queda poco')
    expect(fila(vista, 'Flan').text()).toContain('Sin stock')
  })

  it('el buscador filtra', async () => {
    simularFetch(respuesta(200, STOCK), sinSalidas())
    const vista = await montar()

    await vista.get('input').setValue('carne')

    expect(vista.findAll('.fila').map((f) => f.text())).toHaveLength(1)
  })

  it('si falla, muestra el error y deja reintentar', async () => {
    simularFetch(
      errorDeApi(500, 'error_del_servidor', 'Algo salió mal.'),
      sinSalidas(),
      respuesta(200, STOCK),
    )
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

describe('VistaStock: cargar la producción', () => {
  type Vista = Awaited<ReturnType<typeof montar>>

  function boton(vista: Vista, texto: string) {
    return vista.findAll('button').find((b) => b.text() === texto)!
  }

  function campoDe(vista: Vista, nombre: string) {
    return vista.get(`input[aria-label="Cocinadas de ${nombre}"]`)
  }

  async function guardar(vista: Vista) {
    await vista.get('form.carga').trigger('submit')
    await flushPromises()
  }

  it('los campos aparecen recién al tocar "Cargar producción"', async () => {
    simularFetch(respuesta(200, STOCK), sinSalidas())
    const vista = await montar()
    expect(vista.find('.fila__entrada').exists()).toBe(false)

    await boton(vista, 'Cargar producción').trigger('click')

    expect(vista.findAll('.fila__entrada')).toHaveLength(3)
  })

  it('suma lo anotado, todo junto, y actualiza el stock', async () => {
    const actualizado = [
      { ...STOCK[0], cantidad: 36 },
      { ...STOCK[1], cantidad: 3 },
      { ...STOCK[2], cantidad: 6 },
    ]
    const fetch = simularFetch(respuesta(200, STOCK), sinSalidas(), respuesta(201, actualizado))
    const vista = await montar()
    await boton(vista, 'Cargar producción').trigger('click')

    await campoDe(vista, 'Pollo').setValue('24')
    await campoDe(vista, 'Flan').setValue('6')
    expect(vista.get('.carga__resumen').text()).toBe('Vas a sumar 30 unidades en 2 productos.')
    await guardar(vista)

    const pedido = llamada(fetch, 2)
    expect([pedido.metodo, pedido.direccion]).toEqual(['POST', '/api/produccion'])
    expect(pedido.cuerpo).toEqual({
      items: [
        { producto_id: 1, cantidad: 24 },
        { producto_id: 3, cantidad: 6 },
      ],
    })
    expect(fila(vista, 'Pollo').get('.fila__cantidad').text()).toBe('36')
    expect(vista.text()).toContain('Se sumaron 30 unidades al stock.')
    expect(vista.find('.fila__entrada').exists()).toBe(false)
  })

  it('un número mal escrito se marca y no se guarda nada', async () => {
    const fetch = simularFetch(respuesta(200, STOCK), sinSalidas())
    const vista = await montar()
    await boton(vista, 'Cargar producción').trigger('click')

    await campoDe(vista, 'Pollo').setValue('24')
    await campoDe(vista, 'Carne').setValue('doce')
    await guardar(vista)

    expect(fetch).toHaveBeenCalledTimes(2) // solo la carga inicial (stock y salidas)
    expect(fila(vista, 'Carne').text()).toContain('Un número entre 1 y 1000.')
  })

  it('sin nada anotado, lo avisa', async () => {
    const fetch = simularFetch(respuesta(200, STOCK), sinSalidas())
    const vista = await montar()
    await boton(vista, 'Cargar producción').trigger('click')

    await guardar(vista)

    expect(fetch).toHaveBeenCalledTimes(2)
    expect(vista.text()).toContain('Anotá cuántas se cocinaron')
  })

  it('si la API la rechaza, lo dice y deja lo anotado', async () => {
    simularFetch(
      respuesta(200, STOCK),
      sinSalidas(),
      errorDeApi(400, 'producto_desactivado', "'Flan' está desactivado."),
    )
    const vista = await montar()
    await boton(vista, 'Cargar producción').trigger('click')

    await campoDe(vista, 'Flan').setValue('6')
    await guardar(vista)

    expect(vista.text()).toContain("'Flan' está desactivado.")
    expect((campoDe(vista, 'Flan').element as HTMLInputElement).value).toBe('6')
  })

  it('cancelar cierra la carga sin guardar', async () => {
    const fetch = simularFetch(respuesta(200, STOCK), sinSalidas())
    const vista = await montar()
    await boton(vista, 'Cargar producción').trigger('click')
    await campoDe(vista, 'Pollo').setValue('24')

    await boton(vista, 'Cancelar').trigger('click')

    expect(vista.find('.fila__entrada').exists()).toBe(false)
    expect(fetch).toHaveBeenCalledTimes(2)
  })
})

describe('VistaStock: salidas', () => {
  type Vista = Awaited<ReturnType<typeof montar>>

  const SALIDA = {
    id: 7,
    creado_en: '2026-12-28T23:15:00Z', // 20:15 en Argentina
    usuario_id: 2,
    usuario: 'Ana',
    motivo: 'regalo',
    nota: 'A Juan, por la demora',
    items: [
      { producto_id: 1, nombre: 'Pollo', categoria: 'empanada_comun', cantidad: 2 },
      { producto_id: 3, nombre: 'Flan', categoria: 'postre', cantidad: 1 },
    ],
    anulado: false,
    anulado_en: null,
    anulado_por_id: null,
  }

  function boton(vista: Vista, texto: string, dentro = 'body') {
    const lugar = dentro === 'body' ? vista : vista.get(dentro)
    return lugar.findAll('button').find((b) => b.text() === texto)!
  }

  function campoDe(vista: Vista, nombre: string) {
    return vista.get(`input[aria-label="Salen de ${nombre}"]`)
  }

  async function guardar(vista: Vista) {
    await vista.get('form.carga').trigger('submit')
    await flushPromises()
  }

  it('lista las salidas de hoy, con su motivo, quién, la nota y las anuladas tachadas', async () => {
    const anulada = { ...SALIDA, id: 6, nota: null, anulado: true, motivo: 'consumo_personal' }
    simularFetch(respuesta(200, STOCK), respuesta(200, [anulada, SALIDA]))
    const vista = await montar()

    const filas = vista.findAll('.salida')
    expect(filas).toHaveLength(2)
    // La más nueva primero.
    expect(filas[0]!.text()).toContain('20:15')
    expect(filas[0]!.text()).toContain('2 Pollo, 1 Flan')
    expect(filas[0]!.text()).toContain('Regalo · Ana')
    expect(filas[0]!.text()).toContain('A Juan, por la demora')
    expect(filas[1]!.classes()).toContain('salida--anulada')
    expect(filas[1]!.text()).toContain('Consumo del personal · Ana · Anulada')
    expect(filas[1]!.find('button').exists()).toBe(false) // una anulada no se anula
  })

  it('sin salidas lo dice, y si no se pueden cargar avisa sin romper el stock', async () => {
    simularFetch(respuesta(200, STOCK), sinSalidas())
    const vista = await montar()
    expect(vista.text()).toContain('Hoy no hubo salidas.')

    simularFetch(respuesta(200, STOCK), errorDeApi(500, 'error_del_servidor', 'Algo salió mal.'))
    const otra = await montar()
    expect(otra.text()).toContain('No se pudieron cargar las salidas de hoy.')
    expect(otra.findAll('.fila')).toHaveLength(3)
  })

  it('"Cargar salida" resta lo anotado con su motivo y nota, y actualiza todo', async () => {
    const actualizado = [{ ...STOCK[0], cantidad: 10 }, STOCK[1], STOCK[2]]
    const fetch = simularFetch(
      respuesta(200, STOCK),
      sinSalidas(),
      respuesta(201, SALIDA),
      respuesta(200, actualizado),
      respuesta(200, [SALIDA]),
    )
    const vista = await montar()
    await boton(vista, 'Cargar salida').trigger('click')

    expect(vista.text()).toContain('No toca la caja.')
    expect(vista.find('input[aria-label="Cocinadas de Pollo"]').exists()).toBe(false)
    await campoDe(vista, 'Pollo').setValue('2')
    await vista.get('select').setValue('consumo_personal')
    await vista.get('form.carga input:not([aria-label])').setValue('  Para el cadete ')
    expect(vista.get('.carga__resumen').text()).toBe('Vas a restar 2 unidades en 1 producto.')
    await guardar(vista)

    const pedido = llamada(fetch, 2)
    expect([pedido.metodo, pedido.direccion]).toEqual(['POST', '/api/salidas'])
    expect(pedido.cuerpo).toEqual({
      items: [{ producto_id: 1, cantidad: 2 }],
      motivo: 'consumo_personal',
      nota: 'Para el cadete',
    })
    expect(fila(vista, 'Pollo').get('.fila__cantidad').text()).toBe('10')
    expect(vista.text()).toContain('Salieron 2 unidades del stock.')
    expect(vista.findAll('.salida')).toHaveLength(1)
    expect(vista.find('form.carga').exists()).toBe(false)
  })

  it('el motivo empieza en Regalo y sin nota no la manda', async () => {
    const fetch = simularFetch(
      respuesta(200, STOCK),
      sinSalidas(),
      respuesta(201, SALIDA),
      respuesta(200, STOCK),
      respuesta(200, [SALIDA]),
    )
    const vista = await montar()
    await boton(vista, 'Cargar salida').trigger('click')

    await campoDe(vista, 'Flan').setValue('1')
    await guardar(vista)

    expect(llamada(fetch, 2).cuerpo).toEqual({
      items: [{ producto_id: 3, cantidad: 1 }],
      motivo: 'regalo',
    })
    expect(vista.text()).toContain('Salió 1 unidad del stock.')
  })

  it('sin nada anotado, lo avisa con el texto de la salida', async () => {
    const fetch = simularFetch(respuesta(200, STOCK), sinSalidas())
    const vista = await montar()
    await boton(vista, 'Cargar salida').trigger('click')

    await guardar(vista)

    expect(fetch).toHaveBeenCalledTimes(2)
    expect(vista.text()).toContain('Anotá cuántas salen de al menos un producto.')
  })

  it('anular pide confirmación, y después actualiza el stock y la lista', async () => {
    const fetch = simularFetch(
      respuesta(200, STOCK),
      respuesta(200, [SALIDA]),
      respuesta(200, { ...SALIDA, anulado: true }),
      respuesta(200, STOCK),
      respuesta(200, [{ ...SALIDA, anulado: true }]),
    )
    const vista = await montar()

    await vista.get('button[aria-label="Anular la salida de 2 Pollo, 1 Flan"]').trigger('click')
    const ventana = vista.get('dialog')
    expect(ventana.text()).toContain('2 Pollo, 1 Flan')
    expect(ventana.text()).toContain('vuelven al stock')
    await boton(vista, 'Anular salida', 'dialog').trigger('click')
    await flushPromises()

    const pedido = llamada(fetch, 2)
    expect([pedido.metodo, pedido.direccion]).toEqual(['POST', '/api/salidas/7/anular'])
    expect(vista.find('dialog').exists()).toBe(false)
    expect(vista.get('.salida').classes()).toContain('salida--anulada')
  })
})
