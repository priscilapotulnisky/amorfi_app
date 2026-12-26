/* Cómo se muestran los datos (precios, textos) en toda la app. */

const PESOS = new Intl.NumberFormat('es-AR', {
  style: 'currency',
  currency: 'ARS',
  maximumFractionDigits: 0,
})

/** Un precio en pesos enteros, ej.: 8500 → "$ 8.500". */
export function formatearPrecio(pesos: number): string {
  return PESOS.format(pesos)
}

/**
 * Un texto para comparar en búsquedas: sin tildes, en minúsculas, sin espacios en los
 * bordes y sin letras repetidas seguidas (así "muzarella" y "muzzarella" son iguales).
 */
export function paraBuscar(texto: string): string {
  return texto
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase()
    .trim()
    .replace(/(.)\1+/g, '$1')
}

// La hora de la pizzería, sin importar la zona horaria de la computadora.
const ZONA = 'America/Argentina/Buenos_Aires'

// hourCycle 'h23': la hora de 0 a 23 ("20:35", no "8:35 p. m.").
const HORA = new Intl.DateTimeFormat('es-AR', {
  timeZone: ZONA,
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
})
const FECHA_Y_HORA = new Intl.DateTimeFormat('es-AR', {
  timeZone: ZONA,
  weekday: 'short',
  day: 'numeric',
  month: 'short',
  hour: '2-digit',
  minute: '2-digit',
  hourCycle: 'h23',
})

/** La hora de un momento que manda la API (ISO), ej.: "20:35". */
export function formatearHora(iso: string): string {
  return HORA.format(new Date(iso))
}

/** El día y la hora de un momento que manda la API (ISO), ej.: "vie, 26 dic, 20:35". */
export function formatearFechaYHora(iso: string): string {
  return FECHA_Y_HORA.format(new Date(iso))
}
