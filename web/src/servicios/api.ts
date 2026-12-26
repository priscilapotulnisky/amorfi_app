/*
  Cliente de la API: todos los pedidos del front pasan por acá.

  - Las cookies de sesión viajan solas (son httpOnly: el front no las ve ni las toca).
  - En los pedidos que cambian algo (POST, PATCH, PUT, DELETE) agrega el código CSRF,
    que copia de su cookie (esa sí se puede leer).
  - Si el acceso de 15 minutos venció, renueva la sesión y repite el pedido, sin que se
    note. Si ya no se puede renovar (pasaron las 12 horas o se cerró), avisa.
  - Los errores de la API ({"error": {"codigo", "mensaje"}}) se convierten en ErrorDeApi,
    con el mensaje listo para mostrar.
*/

const BASE = '/api'

/** Un error de la API, con su código (ej.: "pago_invalido") y un mensaje para mostrar. */
export class ErrorDeApi extends Error {
  constructor(
    readonly estado: number, // el código HTTP (0 si no hubo respuesta)
    readonly codigo: string,
    mensaje: string,
    readonly datos: Record<string, unknown> = {}, // lo extra (ej.: "campos", "faltantes")
  ) {
    super(mensaje)
    this.name = 'ErrorDeApi'
  }
}

// Los códigos con los que la API dice que la sesión ya no sirve.
const SESION_PERDIDA = new Set(['no_autenticado', 'sesion_vencida', 'sesion_cerrada'])

type Metodo = 'GET' | 'POST' | 'PATCH' | 'PUT' | 'DELETE'

let alPerderLaSesion: () => void = () => {}

/** Qué hacer cuando la sesión se pierde (ej.: mandar al login). Lo configura la app. */
export function configurarAlPerderLaSesion(accion: () => void): void {
  alPerderLaSesion = accion
}

/** El valor de una cookie que el front puede leer (las de CSRF), o "" si no está. */
export function leerCookie(nombre: string): string {
  const par = document.cookie.split('; ').find((cookie) => cookie.startsWith(`${nombre}=`))
  return par ? decodeURIComponent(par.slice(nombre.length + 1)) : ''
}

async function enviar(
  metodo: Metodo,
  ruta: string,
  cuerpo: unknown,
  cookieCsrf: string,
): Promise<Response> {
  const cabeceras: Record<string, string> = {}
  if (cuerpo !== undefined) cabeceras['Content-Type'] = 'application/json'
  if (metodo !== 'GET') cabeceras['X-CSRF-TOKEN'] = leerCookie(cookieCsrf)
  try {
    return await fetch(BASE + ruta, {
      method: metodo,
      headers: cabeceras,
      body: cuerpo === undefined ? undefined : JSON.stringify(cuerpo),
      credentials: 'same-origin',
    })
  } catch {
    throw new ErrorDeApi(0, 'sin_conexion', 'No se pudo conectar. Revisá la conexión a internet.')
  }
}

/** Lee la respuesta: los datos si salió bien, o lanza un ErrorDeApi. */
async function leer<T>(respuesta: Response): Promise<T> {
  if (respuesta.status === 204) return undefined as T

  const datos: unknown = await respuesta.json().catch(() => null)
  if (respuesta.ok) return datos as T

  const error = (datos as { error?: Record<string, unknown> } | null)?.error
  if (typeof error?.codigo === 'string' && typeof error.mensaje === 'string') {
    const { codigo, mensaje, ...extra } = error
    throw new ErrorDeApi(respuesta.status, codigo, mensaje, extra)
  }
  // Sin el formato de la API (ej.: la API está caída y respondió otro servidor).
  throw new ErrorDeApi(
    respuesta.status,
    'error_del_servidor',
    'Hubo un problema con el servidor. Probá de nuevo en un rato.',
  )
}

// Si varios pedidos encuentran el acceso vencido a la vez, se renueva una sola vez.
let renovacionEnCurso: Promise<boolean> | null = null

/** Pide un acceso nuevo con el token de renovación. Devuelve si se pudo. */
function renovar(): Promise<boolean> {
  renovacionEnCurso ??= enviar('POST', '/sesion/renovar', undefined, 'csrf_refresh_token')
    .then((respuesta) => respuesta.ok)
    .catch(() => false)
    .finally(() => {
      renovacionEnCurso = null
    })
  return renovacionEnCurso
}

async function pedir<T>(metodo: Metodo, ruta: string, cuerpo?: unknown): Promise<T> {
  let respuesta = await enviar(metodo, ruta, cuerpo, 'csrf_access_token')

  if (respuesta.status === 401) {
    const codigo = await respuesta
      .clone()
      .json()
      .then((datos: { error?: { codigo?: string } }) => datos.error?.codigo)
      .catch(() => undefined)

    if (codigo === 'token_vencido') {
      if (await renovar()) {
        respuesta = await enviar(metodo, ruta, cuerpo, 'csrf_access_token')
      } else {
        alPerderLaSesion()
        throw new ErrorDeApi(401, 'sesion_vencida', 'La sesión venció. Iniciá sesión de nuevo.')
      }
    } else if (codigo && SESION_PERDIDA.has(codigo) && ruta !== '/sesion') {
      // En /sesion (entrar o consultar) un 401 es normal: lo maneja quien pregunta.
      alPerderLaSesion()
    }
  }
  return leer<T>(respuesta)
}

export const api = {
  obtener: <T>(ruta: string) => pedir<T>('GET', ruta),
  crear: <T>(ruta: string, cuerpo?: unknown) => pedir<T>('POST', ruta, cuerpo),
  modificar: <T>(ruta: string, cuerpo: unknown) => pedir<T>('PATCH', ruta, cuerpo),
  reemplazar: <T>(ruta: string, cuerpo: unknown) => pedir<T>('PUT', ruta, cuerpo),
  borrar: <T>(ruta: string) => pedir<T>('DELETE', ruta),
}

/**
 * Cierra la sesión en la API. Usa el código CSRF de renovación, porque cerrar sesión
 * se hace con ese token (así funciona aunque el acceso de 15 minutos haya vencido).
 */
export async function cerrarSesionEnLaApi(): Promise<void> {
  const respuesta = await enviar('DELETE', '/sesion', undefined, 'csrf_refresh_token')
  await leer<void>(respuesta)
}

/** Una página de resultados, como las devuelve la API en los listados largos. */
export interface Pagina<T> {
  resultados: T[]
  total: number // cuántos hay en total (en todas las páginas)
  pagina: number
  por_pagina: number
}
