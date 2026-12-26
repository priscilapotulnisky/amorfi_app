/* Reglas del cobro (puras: sin API ni pantalla, se prueban solas). */
import { leerMonto } from './productos'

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
