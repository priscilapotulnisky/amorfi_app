import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia, type Pinia } from 'pinia'
import { createMemoryHistory, type Router } from 'vue-router'

import { crearRouter } from '@/router'
import { useSesion } from '@/almacenes/sesion'
import VistaLogin from '@/vistas/VistaLogin.vue'

import { ANA, errorDeApi, respuesta, simularFetch } from './ayudantes'

let pinia: Pinia
let router: Router

// Cada prueba con su propia app: sin sesión, en el login.
beforeEach(async () => {
  pinia = createPinia()
  setActivePinia(pinia)
  router = crearRouter(createMemoryHistory())
  simularFetch(errorDeApi(401, 'no_autenticado')) // al abrir, no hay sesión
  await router.push('/entrar')
})

enableAutoUnmount(afterEach)

afterEach(() => {
  vi.unstubAllGlobals()
})

function montar() {
  return mount(VistaLogin, { global: { plugins: [pinia, router] } })
}

async function completar(vista: ReturnType<typeof montar>, usuario: string, contrasena: string) {
  const [campoUsuario, campoContrasena] = vista.findAll('input')
  await campoUsuario!.setValue(usuario)
  await campoContrasena!.setValue(contrasena)
  await vista.get('form').trigger('submit')
  await flushPromises()
}

// Después de entrar se espera con vi.waitFor: la pantalla de inicio se carga aparte
// (import dinámico) y la dirección cambia un momento después.

describe('VistaLogin', () => {
  it('muestra el formulario', () => {
    const vista = montar()

    expect(vista.get('h1').text()).toBe('Entrar')
    expect(vista.get('input[type="password"]').attributes('autocomplete')).toBe('current-password')
  })

  it('pide los dos campos (y no llama a la API)', async () => {
    const fetch = simularFetch()
    const vista = montar()

    await vista.get('form').trigger('submit')

    expect(vista.text()).toContain('Escribí tu usuario.')
    expect(vista.text()).toContain('Escribí tu contraseña.')
    expect(fetch).not.toHaveBeenCalled()
  })

  it('un usuario de puros espacios no vale', async () => {
    const vista = montar()

    await completar(vista, '   ', 'una contraseña')

    expect(vista.text()).toContain('Escribí tu usuario.')
  })

  it('con usuario y contraseña correctos, entra y va al inicio', async () => {
    simularFetch(respuesta(200, ANA))
    const vista = montar()

    await completar(vista, '  ana ', 'una contraseña')

    expect(useSesion().usuario).toEqual(ANA)
    await vi.waitFor(() => expect(router.currentRoute.value.fullPath).toBe('/'))
  })

  it('si no son correctos, muestra el mensaje de la API y borra la contraseña', async () => {
    simularFetch(errorDeApi(401, 'credenciales_invalidas', 'Usuario o contraseña incorrectos.'))
    const vista = montar()

    await completar(vista, 'ana', 'otra')

    expect(vista.get('[role="alert"]').text()).toBe('Usuario o contraseña incorrectos.')
    expect((vista.get('input[type="password"]').element as HTMLInputElement).value).toBe('')
    expect(router.currentRoute.value.name).toBe('login')
  })

  it('vuelve a la pantalla que se quería ver', async () => {
    await router.push('/entrar?volver=/?pestana=caja')
    simularFetch(respuesta(200, ANA))
    const vista = montar()

    await completar(vista, 'ana', 'una contraseña')

    await vi.waitFor(() => expect(router.currentRoute.value.fullPath).toBe('/?pestana=caja'))
  })

  it('no sale a otro sitio aunque se lo pidan', async () => {
    await router.push('/entrar?volver=//sitio-falso.com')
    simularFetch(respuesta(200, ANA))
    const vista = montar()

    await completar(vista, 'ana', 'una contraseña')

    await vi.waitFor(() => expect(router.currentRoute.value.fullPath).toBe('/'))
  })
})
