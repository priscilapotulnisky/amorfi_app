/* Reglas de la pantalla de historial (puras: sin API ni pantalla, se prueban solas). */
import type { FormaDePizza, Venta } from '@/servicios/ventas'

import { nombreConForma } from './carta'

// en-CA escribe las fechas como "AAAA-MM-DD", el formato que usan la API y <input type="date">.
const DIA_EN_ARGENTINA = new Intl.DateTimeFormat('en-CA', {
  timeZone: 'America/Argentina/Buenos_Aires',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
})

/** El día de hoy en Argentina, "AAAA-MM-DD" (aunque la computadora tenga otra zona). */
export function hoyEnArgentina(ahora: Date = new Date()): string {
  return DIA_EN_ARGENTINA.format(ahora)
}

/** Cuántos ítems se nombran como mucho en el resumen de una venta. */
const ITEMS_EN_EL_RESUMEN = 3

/** Lo vendido en una línea, ej.: "2 Muzzarella · Piedra, 6 Carne, Baño y 2 más". */
export function resumirItems(venta: Venta): string {
  return resumirLineas(venta.items)
}

/** Igual que resumirItems, para cualquier lista de ítems (también los de un pedido por cobrar). */
export function resumirLineas(
  items: { nombre: string; forma: FormaDePizza | null; cantidad: number }[],
): string {
  const nombres = items.map((item) => {
    const nombre = nombreConForma(item.nombre, item.forma)
    return item.cantidad > 1 ? `${item.cantidad} ${nombre}` : nombre
  })
  const mostrados = nombres.slice(0, ITEMS_EN_EL_RESUMEN).join(', ')
  const resto = nombres.length - ITEMS_EN_EL_RESUMEN
  return resto > 0 ? `${mostrados} y ${resto} más` : mostrados
}

/** Cómo se pagó: un solo medio, o "Dividido" si fue en partes. */
export function textoDelPago(venta: Venta): string {
  const medios = [
    { monto: venta.pagado_efectivo, texto: 'Efectivo' },
    { monto: venta.pagado_transferencia, texto: 'Mercado Pago' },
    { monto: venta.pagado_credito, texto: 'Crédito' },
  ].filter((medio) => medio.monto > 0)
  if (medios.length > 1) return 'Dividido'
  return medios[0]?.texto ?? 'Efectivo' // una venta de $0 (todo descontado): efectivo
}

/** El primer día del mes de una fecha "AAAA-MM-DD". */
export function primerDiaDelMes(dia: string): string {
  return `${dia.slice(0, 8)}01`
}

const UNIDADES = new Intl.NumberFormat('es-AR', { maximumFractionDigits: 1 })

/** Unidades vendidas: enteras, o con ",5" por el miti miti (ej.: "3,5"). */
export function formatearUnidades(unidades: number): string {
  return UNIDADES.format(unidades)
}
