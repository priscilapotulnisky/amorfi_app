/* Reglas del cobro (puras: sin API ni pantalla, se prueban solas). */
import type { MedioDePrecios } from '@/servicios/ventas'

import { formatearPrecio } from './formato'
import { leerMonto } from './productos'

/** Cuánto se paga en cada medio (las tres partes suman el total). */
export interface Pagos {
  efectivo: number
  transferencia: number
  credito: number
}

export interface Reparto {
  pagos: Pagos | null // null si lo escrito todavía no cierra
  errores: { efectivo?: string; transferencia?: string }
}

/**
 * Cómo se reparte el total entre los medios.
 * - Sin dividir: todo con el medio de los precios.
 * - Dividido, con precios de efectivo o transferencia: lo escrito va en efectivo y el
 *   resto por transferencia.
 * - Dividido, con precios de crédito: lo escrito en efectivo y en transferencia (vacío
 *   es 0), y el resto con crédito; algo tiene que quedar para el crédito.
 */
export function repartirPagos(
  medio: MedioDePrecios,
  total: number,
  dividir: boolean,
  escritos: { efectivo: string; transferencia: string },
): Reparto {
  if (!dividir) {
    const pagos = { efectivo: 0, transferencia: 0, credito: 0 }
    pagos[medio] = total
    return { pagos, errores: {} }
  }

  if (medio !== 'credito') {
    if (!escritos.efectivo.trim()) return { pagos: null, errores: {} }
    const efectivo = leerMonto(escritos.efectivo)
    if (efectivo === null || efectivo > total)
      return {
        pagos: null,
        errores: { efectivo: `Un monto en pesos, hasta ${formatearPrecio(total)}.` },
      }
    return { pagos: { efectivo, transferencia: total - efectivo, credito: 0 }, errores: {} }
  }

  const leer = (texto: string) => (texto.trim() ? leerMonto(texto) : 0)
  const efectivo = leer(escritos.efectivo)
  const transferencia = leer(escritos.transferencia)
  const errores: Reparto['errores'] = {}
  if (efectivo === null) errores.efectivo = 'Un monto en pesos, sin centavos.'
  if (transferencia === null) errores.transferencia = 'Un monto en pesos, sin centavos.'
  if (efectivo === null || transferencia === null) return { pagos: null, errores }
  if (efectivo + transferencia >= total) {
    const aviso = `Entre efectivo y transferencia, menos de ${formatearPrecio(total)}: el resto va con crédito.`
    return { pagos: null, errores: { efectivo: aviso } }
  }
  return { pagos: { efectivo, transferencia, credito: total - efectivo - transferencia }, errores }
}

/** Lo que sale de comparar con cuánto paga el cliente y lo que hay que cobrarle en efectivo. */
export type Vuelto =
  | { estado: 'vacio' } // no se escribió nada: se cobra justo
  | { estado: 'invalido' } // lo escrito no es un monto
  | { estado: 'falta'; monto: number } // dio menos de lo que tiene que pagar
  | { estado: 'vuelto'; monto: number } // dio lo justo (vuelto 0) o más

/**
 * El vuelto a partir de cuánto dice que paga ("20000", "20.000" o "$ 20.000") y lo que
 * hay que cobrarle en efectivo. Solo se calcula: no se guarda en la venta.
 */
export function calcularVuelto(pagaConEscrito: string, enEfectivo: number): Vuelto {
  if (!pagaConEscrito.trim()) return { estado: 'vacio' }
  const pagaCon = leerMonto(pagaConEscrito)
  if (pagaCon === null) return { estado: 'invalido' }
  if (pagaCon < enEfectivo) return { estado: 'falta', monto: enEfectivo - pagaCon }
  return { estado: 'vuelto', monto: pagaCon - enEfectivo }
}
