import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'
import { createMemoryHistory, type Router } from 'vue-router'

import { crearRouter } from '@/router'

import { ANA, errorDeApi, respuesta, simularFetch } from './ayudantes'

let router: Router

beforeEach(() => {
  setActivePinia(createPinia())
  router = crearRouter(createMemoryHistory())
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('protección de las pantallas', () => {
  it('sin sesión, lleva al login y recuerda adónde se iba', async () => {
    simularFetch(errorDeApi(401, 'no_autenticado'))

    await router.push('/otra-pantalla?x=1')

    // La dirección desconocida lleva al inicio, y el inicio pide sesión.
    expect(router.currentRoute.value.name).toBe('login')
  })

  it('con sesión abierta, el login lleva al inicio', async () => {
    simularFetch(respuesta(200, ANA))

    await router.push('/entrar')

    expect(router.currentRoute.value.name).toBe('inicio')
  })

  it('le pregunta a la API una sola vez', async () => {
    const fetch = simularFetch(respuesta(200, ANA))

    await router.push('/')
    await router.push('/entrar')

    expect(fetch).toHaveBeenCalledOnce()
  })
})

describe('pantallas del administrador', () => {
  it('el empleado que entra al resumen va al inicio', async () => {
    simularFetch(respuesta(200, ANA))

    await router.push('/resumen')

    expect(router.currentRoute.value.name).toBe('inicio')
  })

  it('el administrador entra al resumen', async () => {
    simularFetch(respuesta(200, { ...ANA, rol: 'administrador' }))

    await router.push('/resumen')

    expect(router.currentRoute.value.name).toBe('resumen')
  })
})
