import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia, type Pinia } from 'pinia'
import { createMemoryHistory, type Router } from 'vue-router'

import { crearRouter } from '@/router'
import { useImpresion } from '@/almacenes/impresion'
import { useSesion } from '@/almacenes/sesion'
import App from '@/App.vue'
import { opcionesPara } from '@/componentes/menu'

import { ANA, errorDeApi, llamada, respuesta, simularFetch } from './ayudantes'

let pinia: Pinia
let router: Router

// Cada prueba con su propia app, con Ana (empleada) adentro, en el inicio.
beforeEach(async () => {
  pinia = createPinia()
  setActivePinia(pinia)
  router = crearRouter(createMemoryHistory())
  simularFetch(respuesta(200, ANA))
  await router.push('/')
})

enableAutoUnmount(afterEach)

afterEach(() => {
  vi.unstubAllGlobals()
})

// Se monta la app completa: la plantilla la pone el router alrededor de cada pantalla.
function montar() {
  return mount(App, { global: { plugins: [pinia, router] } })
}

describe('PlantillaApp', () => {
  it('el ticket a imprimir va en su zona, directo en <body> (fuera de la app)', async () => {
    montar()
    await flushPromises()

    useImpresion().ticket = {
      tipo: 'comanda',
      comanda: {
        titulo: 'PEDIDO #5',
        momento: '2026-12-27T23:35:00Z',
        cliente: null,
        nota: null,
        grupos: [{ titulo: 'FATAY', renglones: [{ cantidad: 1, nombre: 'Fatay' }] }],
      },
    }
    await flushPromises()

    const zona = document.querySelector('body > .zona-de-impresion')
    expect(zona?.textContent).toContain('PEDIDO #5')
    expect(zona?.textContent).toContain('Fatay')
  })

  it('muestra quién entró y el menú', () => {
    const plantilla = montar()

    expect(plantilla.get('.encabezado__nombre').text()).toBe('Ana')
    const textos = plantilla.findAll('.menu__opcion').map((opcion) => opcion.text())
    expect(textos).toEqual(['Inicio', 'Vender', 'Stock', 'Caja', 'Historial', 'Carta'])
  })

  it('marca la pantalla en la que se está', async () => {
    const plantilla = montar()

    await router.push('/carta')
    await flushPromises()

    const activa = plantilla.get('.menu__opcion--activa')
    expect(activa.text()).toBe('Carta')
    expect(activa.attributes('aria-current')).toBe('page')
  })

  it('salir avisa a la API y vuelve al login', async () => {
    // El inicio pide primero la caja, el stock y los pedidos por cobrar; después viene la salida.
    const fetch = simularFetch(
      errorDeApi(404, 'no_hay_caja_abierta'),
      respuesta(200, []),
      respuesta(200, []),
      respuesta(204),
    )
    const plantilla = montar()
    await flushPromises()

    await plantilla.get('.encabezado__salir').trigger('click')
    await flushPromises()

    expect(llamada(fetch, 3).metodo).toBe('DELETE')
    expect(useSesion().entro).toBe(false)
    await vi.waitFor(() => expect(router.currentRoute.value.name).toBe('login'))
  })

  it('aunque la API no responda, sale igual', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn<typeof fetch>().mockRejectedValue(new TypeError('Failed to fetch')),
    )
    const plantilla = montar()

    await plantilla.get('.encabezado__salir').trigger('click')
    await flushPromises()

    expect(useSesion().entro).toBe(false)
    await vi.waitFor(() => expect(router.currentRoute.value.name).toBe('login'))
  })
})

describe('opciones del menú', () => {
  it('el empleado no ve las opciones del administrador', () => {
    const opciones = [
      { nombre: 'carta', texto: 'Carta', icono: 'carta' as const },
      { nombre: 'usuarios', texto: 'Usuarios', icono: 'inicio' as const, soloAdministrador: true },
    ]

    expect(opcionesPara(false, opciones).map((o) => o.nombre)).toEqual(['carta'])
    expect(opcionesPara(true, opciones).map((o) => o.nombre)).toEqual(['carta', 'usuarios'])
  })

  it('todos ven Inicio, Vender, Stock, Caja, Historial y Carta', () => {
    expect(opcionesPara(false).map((o) => o.nombre)).toEqual([
      'inicio',
      'vender',
      'stock',
      'caja',
      'historial',
      'carta',
    ])
  })

  it('el administrador además ve el Resumen y los Usuarios', () => {
    expect(opcionesPara(true).map((o) => o.nombre)).toEqual(
      expect.arrayContaining(['resumen', 'usuarios']),
    )
    expect(opcionesPara(false).map((o) => o.nombre)).not.toContain('resumen')
    expect(opcionesPara(false).map((o) => o.nombre)).not.toContain('usuarios')
  })
})
