import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { api, cerrarSesionEnLaApi, configurarAlPerderLaSesion, ErrorDeApi } from '@/servicios/api'

import { errorDeApi, llamada, respuesta, simularFetch } from './ayudantes'

let alPerderLaSesion: ReturnType<typeof vi.fn<() => void>>

beforeEach(() => {
  document.cookie = 'csrf_access_token=codigo-acceso; path=/'
  document.cookie = 'csrf_refresh_token=codigo-renovacion; path=/'
  alPerderLaSesion = vi.fn<() => void>()
  configurarAlPerderLaSesion(alPerderLaSesion)
})

afterEach(() => {
  vi.unstubAllGlobals()
})

describe('pedidos', () => {
  it('un GET trae los datos y no manda código CSRF', async () => {
    const fetch = simularFetch(respuesta(200, [{ id: 1 }]))

    const datos = await api.obtener('/productos')

    expect(datos).toEqual([{ id: 1 }])
    const { direccion, metodo, cabeceras, credenciales } = llamada(fetch, 0)
    expect([direccion, metodo, credenciales]).toEqual(['/api/productos', 'GET', 'same-origin'])
    expect(cabeceras['X-CSRF-TOKEN']).toBeUndefined()
  })

  it('un pedido que cambia algo manda el código CSRF y el cuerpo en JSON', async () => {
    const fetch = simularFetch(respuesta(201, { id: 7 }))

    await api.crear('/ventas', { total: 8000 })

    const { metodo, cabeceras, cuerpo } = llamada(fetch, 0)
    expect(metodo).toBe('POST')
    expect(cabeceras['X-CSRF-TOKEN']).toBe('codigo-acceso')
    expect(cabeceras['Content-Type']).toBe('application/json')
    expect(cuerpo).toEqual({ total: 8000 })
  })

  it('una respuesta sin contenido (204) no falla', async () => {
    simularFetch(respuesta(204))

    await expect(api.borrar('/algo')).resolves.toBeUndefined()
  })
})

describe('errores', () => {
  it('convierte el error de la API, con sus datos extra', async () => {
    simularFetch(
      respuesta(400, {
        error: { codigo: 'stock_insuficiente', mensaje: 'No hay stock.', faltantes: [1] },
      }),
    )

    const error = await api.crear('/ventas', {}).catch((e: unknown) => e)

    expect(error).toBeInstanceOf(ErrorDeApi)
    expect(error).toMatchObject({
      estado: 400,
      codigo: 'stock_insuficiente',
      message: 'No hay stock.',
      datos: { faltantes: [1] },
    })
  })

  it('una respuesta que no es de la API da un error genérico', async () => {
    simularFetch(new Response('<html>Bad Gateway</html>', { status: 502 }))

    await expect(api.obtener('/productos')).rejects.toMatchObject({
      estado: 502,
      codigo: 'error_del_servidor',
    })
  })

  it('sin conexión da un error claro', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn<typeof fetch>().mockRejectedValue(new TypeError('Failed to fetch')),
    )

    await expect(api.obtener('/productos')).rejects.toMatchObject({
      estado: 0,
      codigo: 'sin_conexion',
    })
  })
})

describe('renovación de la sesión', () => {
  it('si el acceso venció, renueva y repite el pedido', async () => {
    const fetch = simularFetch(
      errorDeApi(401, 'token_vencido'),
      respuesta(200, {}), // la renovación
      respuesta(200, [{ id: 1 }]), // el pedido repetido
    )

    const datos = await api.obtener('/productos')

    expect(datos).toEqual([{ id: 1 }])
    const renovacion = llamada(fetch, 1)
    expect([renovacion.direccion, renovacion.metodo]).toEqual(['/api/sesion/renovar', 'POST'])
    expect(renovacion.cabeceras['X-CSRF-TOKEN']).toBe('codigo-renovacion')
    expect(alPerderLaSesion).not.toHaveBeenCalled()
  })

  it('si varios pedidos encuentran el acceso vencido, renueva una sola vez', async () => {
    // Hasta que se renueva, todo pedido da "acceso vencido"; después, sale bien.
    const direcciones: string[] = []
    const fetch = vi.fn<typeof globalThis.fetch>(async (direccion): Promise<Response> => {
      direcciones.push(String(direccion))
      if (direccion === '/api/sesion/renovar') return respuesta(200, {})
      const yaRenovo = direcciones.includes('/api/sesion/renovar')
      return yaRenovo ? respuesta(200, { ok: true }) : errorDeApi(401, 'token_vencido')
    })
    vi.stubGlobal('fetch', fetch)

    await Promise.all([api.obtener('/a'), api.obtener('/b')])

    const renovaciones = direcciones.filter((d) => d === '/api/sesion/renovar')
    expect(renovaciones).toHaveLength(1)
  })

  it('si no se puede renovar, avisa que se perdió la sesión', async () => {
    simularFetch(errorDeApi(401, 'token_vencido'), errorDeApi(401, 'sesion_vencida'))

    await expect(api.obtener('/productos')).rejects.toMatchObject({ codigo: 'sesion_vencida' })
    expect(alPerderLaSesion).toHaveBeenCalledOnce()
  })

  it('si la sesión se cerró, avisa', async () => {
    simularFetch(errorDeApi(401, 'sesion_cerrada'))

    await expect(api.obtener('/productos')).rejects.toMatchObject({ codigo: 'sesion_cerrada' })
    expect(alPerderLaSesion).toHaveBeenCalledOnce()
  })

  it('al entrar o consultar la sesión, un 401 no es "sesión perdida"', async () => {
    simularFetch(errorDeApi(401, 'credenciales_invalidas'), errorDeApi(401, 'no_autenticado'))

    await expect(api.crear('/sesion', {})).rejects.toBeInstanceOf(ErrorDeApi)
    await expect(api.obtener('/sesion')).rejects.toBeInstanceOf(ErrorDeApi)
    expect(alPerderLaSesion).not.toHaveBeenCalled()
  })
})

describe('cerrar sesión', () => {
  it('usa el código CSRF de renovación', async () => {
    const fetch = simularFetch(respuesta(204))

    await cerrarSesionEnLaApi()

    const { direccion, metodo, cabeceras } = llamada(fetch, 0)
    expect([direccion, metodo]).toEqual(['/api/sesion', 'DELETE'])
    expect(cabeceras['X-CSRF-TOKEN']).toBe('codigo-renovacion')
  })
})
