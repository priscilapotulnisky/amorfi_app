/* Pedidos de la caja a la API. */
import { api, ErrorDeApi, type Pagina } from './api'

export type MedioDePago = 'efectivo' | 'transferencia'

export interface Gasto {
  id: number
  caja_id: number
  creado_en: string
  usuario_id: number
  descripcion: string
  monto: number
  medio: MedioDePago
  anulado: boolean
  anulado_en: string | null
  anulado_por_id: number | null
}

/** La caja con sus números: lo inicial, lo vendido, los gastos y lo que debería haber. */
export interface Caja {
  id: number
  abierta: boolean
  abierta_en: string
  abierta_por_id: number
  efectivo_inicial: number
  transferencia_inicial: number // el saldo de Mercado Pago
  cerrada_en: string | null
  cerrada_por_id: number | null
  cantidad_de_ventas: number
  ventas_efectivo: number
  ventas_transferencia: number
  ventas_credito: number // entra a Mercado Pago (ya suma en transferencia_esperada)
  total_vendido: number
  gastos_efectivo: number
  gastos_transferencia: number
  efectivo_esperado: number
  transferencia_esperada: number
  gastos: Gasto[]
}

/** La caja abierta, o null si no hay ninguna. */
export async function consultarCajaAbierta(): Promise<Caja | null> {
  try {
    return await api.obtener<Caja>('/caja')
  } catch (error) {
    if (error instanceof ErrorDeApi && error.codigo === 'no_hay_caja_abierta') return null
    throw error
  }
}

/** Abre la caja de la jornada con el efectivo y el saldo de Mercado Pago iniciales. */
export function abrirCaja(efectivo_inicial: number, transferencia_inicial: number): Promise<Caja> {
  return api.crear<Caja>('/caja', { efectivo_inicial, transferencia_inicial })
}

/** Anota un gasto en la caja abierta. */
export function cargarGasto(
  descripcion: string,
  monto: number,
  medio: MedioDePago,
): Promise<Gasto> {
  return api.crear<Gasto>('/gastos', { descripcion, monto, medio })
}

/** Anula un gasto (no se borra: queda marcado). Solo si su caja sigue abierta. */
export function anularGasto(id: number): Promise<Gasto> {
  return api.crear<Gasto>(`/gastos/${id}/anular`)
}

/** Cierra la caja abierta y devuelve la foto de sus números. */
export function cerrarCaja(): Promise<Caja> {
  return api.crear<Caja>('/caja/cerrar')
}

/** Las cajas (la abierta y las cerradas), de la más nueva a la más vieja, de a páginas. */
export function listarCajas(pagina = 1, por_pagina = 20): Promise<Pagina<Caja>> {
  return api.obtener<Pagina<Caja>>(`/cajas?pagina=${pagina}&por_pagina=${por_pagina}`)
}
