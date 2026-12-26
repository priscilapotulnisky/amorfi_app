import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

import { useSesion } from '@/almacenes/sesion'

import { ANA, errorDeApi, llamada, respuesta, simularFetch } from './ayudantes'

beforeEach(() => {
  setActivePinia(createPinia())
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('store de sesión', () => {
  it('al entrar guarda el usuario', async () => {
    const fetch = simularFetch(respuesta(200, ANA))
    const sesion = useSesion()

    await sesion.entrar('ana', 'una contraseña')

    expect(sesion.usuario).toEqual(ANA)
    expect(sesion.entro).toBe(true)
    expect(sesion.esAdministrador).toBe(false)
    expect(llamada(fetch, 0).cuerpo).toEqual({
      nombre_usuario: 'ana',
      contrasena: 'una contraseña',
    })
  })

  it('si la contraseña no es correcta, no entra', async () => {
    simularFetch(errorDeApi(401, 'credenciales_invalidas', 'Usuario o contraseña incorrectos.'))
    const sesion = useSesion()

    await expect(sesion.entrar('ana', 'otra')).rejects.toThrow('Usuario o contraseña incorrectos.')
    expect(sesion.entro).toBe(false)
  })

  it('revisar encuentra una sesión abierta', async () => {
    simularFetch(respuesta(200, { ...ANA, rol: 'administrador' }))
    const sesion = useSesion()

    await sesion.revisar()

    expect(sesion.revisada).toBe(true)
    expect(sesion.esAdministrador).toBe(true)
  })

  it('revisar sin sesión no es un error', async () => {
    simularFetch(errorDeApi(401, 'no_autenticado'))
    const sesion = useSesion()

    await sesion.revisar()

    expect(sesion.revisada).toBe(true)
    expect(sesion.entro).toBe(false)
  })

  it('al salir avisa a la API y olvida al usuario', async () => {
    const fetch = simularFetch(respuesta(200, ANA), respuesta(204))
    const sesion = useSesion()
    await sesion.entrar('ana', 'una contraseña')

    await sesion.salir()

    expect(llamada(fetch, 1).metodo).toBe('DELETE')
    expect(sesion.entro).toBe(false)
  })

  it('aunque la API no responda, al salir se olvida', async () => {
    simularFetch(respuesta(200, ANA))
    const sesion = useSesion()
    await sesion.entrar('ana', 'una contraseña')
    vi.stubGlobal(
      'fetch',
      vi.fn<typeof fetch>().mockRejectedValue(new TypeError('Failed to fetch')),
    )

    await expect(sesion.salir()).rejects.toThrow('No se pudo conectar')
    expect(sesion.entro).toBe(false)
  })
})
