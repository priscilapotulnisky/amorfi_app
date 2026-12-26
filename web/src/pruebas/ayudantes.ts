/* Ayudantes de las pruebas: simular las respuestas de la API. */
import { vi } from 'vitest'

/** Una respuesta como las de la API. */
export function respuesta(estado: number, cuerpo?: unknown): Response {
  if (cuerpo === undefined) return new Response(null, { status: estado })
  return new Response(JSON.stringify(cuerpo), {
    status: estado,
    headers: { 'Content-Type': 'application/json' },
  })
}

/** Un error con el formato de la API. */
export function errorDeApi(estado: number, codigo: string, mensaje = 'Mensaje de la API.') {
  return respuesta(estado, { error: { codigo, mensaje } })
}

/** Reemplaza fetch: cada llamada devuelve la siguiente respuesta de la lista. */
export function simularFetch(...respuestas: Response[]) {
  const simulado = vi.fn<typeof fetch>()
  for (const r of respuestas) simulado.mockResolvedValueOnce(r)
  vi.stubGlobal('fetch', simulado)
  return simulado
}

/** Lo que se mandó en la llamada n (desde 0): método, dirección, cabeceras y cuerpo. */
export function llamada(simulado: ReturnType<typeof simularFetch>, n: number) {
  const [direccion, opciones] = simulado.mock.calls[n]!
  return {
    direccion,
    metodo: opciones?.method,
    cabeceras: (opciones?.headers ?? {}) as Record<string, string>,
    cuerpo: opciones?.body ? JSON.parse(opciones.body as string) : undefined,
    credenciales: opciones?.credentials,
  }
}

export const ANA = { id: 1, nombre_usuario: 'ana', nombre: 'Ana', rol: 'empleado' } as const
