import { afterEach, describe, expect, it, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'

import VistaStock from '@/vistas/VistaStock.vue'

import { errorDeApi, llamada, respuesta, simularFetch } from './ayudantes'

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
    simularFetch(respuesta(200, STOCK))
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
    const fetch = simularFetch(respuesta(200, STOCK), respuesta(201, actualizado))
    const vista = await montar()
    await boton(vista, 'Cargar producción').trigger('click')

    await campoDe(vista, 'Pollo').setValue('24')
    await campoDe(vista, 'Flan').setValue('6')
    expect(vista.get('.carga__resumen').text()).toBe('Vas a sumar 30 unidades en 2 productos.')
    await guardar(vista)

    const pedido = llamada(fetch, 1)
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
    const fetch = simularFetch(respuesta(200, STOCK))
    const vista = await montar()
    await boton(vista, 'Cargar producción').trigger('click')

    await campoDe(vista, 'Pollo').setValue('24')
    await campoDe(vista, 'Carne').setValue('doce')
    await guardar(vista)

    expect(fetch).toHaveBeenCalledTimes(1) // solo la carga inicial
    expect(fila(vista, 'Carne').text()).toContain('Un número entre 1 y 1000.')
  })

  it('sin nada anotado, lo avisa', async () => {
    const fetch = simularFetch(respuesta(200, STOCK))
    const vista = await montar()
    await boton(vista, 'Cargar producción').trigger('click')

    await guardar(vista)

    expect(fetch).toHaveBeenCalledTimes(1)
    expect(vista.text()).toContain('Anotá cuántas se cocinaron')
  })

  it('si la API la rechaza, lo dice y deja lo anotado', async () => {
    simularFetch(
      respuesta(200, STOCK),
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
    const fetch = simularFetch(respuesta(200, STOCK))
    const vista = await montar()
    await boton(vista, 'Cargar producción').trigger('click')
    await campoDe(vista, 'Pollo').setValue('24')

    await boton(vista, 'Cancelar').trigger('click')

    expect(vista.find('.fila__entrada').exists()).toBe(false)
    expect(fetch).toHaveBeenCalledTimes(1)
  })
})
