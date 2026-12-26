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
