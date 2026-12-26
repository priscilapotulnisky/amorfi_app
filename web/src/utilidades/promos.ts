/* Reglas del formulario de promos (puras: sin API ni pantalla, se prueban solas). */
import type { CambiosDePromo, Promo } from '@/servicios/catalogo'

import { leerPrecio } from './productos'

/** Lo que tiene el formulario: los precios como texto, tal como los escribió la persona. */
export interface FormularioDePromo {
  precioEfectivo: string
  porTransferencia: boolean // false: solo en efectivo (como la docena)
  precioTransferencia: string
  activo: boolean
}

export type ErroresDePromo = Partial<Record<'precioEfectivo' | 'precioTransferencia', string>>

export function formularioDePromo(promo: Promo): FormularioDePromo {
  return {
    precioEfectivo: String(promo.precio_efectivo),
    porTransferencia: promo.precio_transferencia !== null,
    precioTransferencia: String(promo.precio_transferencia ?? ''),
    activo: promo.activo,
  }
}

/** Controla el formulario. Devuelve los errores por campo (vacío si está todo bien). */
export function controlarPromo(formulario: FormularioDePromo): ErroresDePromo {
  const errores: ErroresDePromo = {}
  const mensaje = 'Un precio en pesos, sin centavos (ej.: 25000).'
  if (leerPrecio(formulario.precioEfectivo) === null) errores.precioEfectivo = mensaje
  if (formulario.porTransferencia && leerPrecio(formulario.precioTransferencia) === null)
    errores.precioTransferencia = mensaje
  return errores
}

/** Solo lo que cambió respecto de la promo. Solo con un formulario ya controlado. */
export function cambiosDePromo(promo: Promo, formulario: FormularioDePromo): CambiosDePromo {
  const cambios: CambiosDePromo = {}
  const efectivo = leerPrecio(formulario.precioEfectivo)!
  const transferencia = formulario.porTransferencia
    ? leerPrecio(formulario.precioTransferencia)!
    : null
  if (efectivo !== promo.precio_efectivo) cambios.precio_efectivo = efectivo
  if (transferencia !== promo.precio_transferencia) cambios.precio_transferencia = transferencia
  if (formulario.activo !== promo.activo) cambios.activo = formulario.activo
  return cambios
}
