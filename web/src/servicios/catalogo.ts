/* Pedidos del catálogo a la API: productos y promos. */
import { api } from './api'

export type Categoria =
  'pizza' | 'empanada_comun' | 'empanada_especial' | 'fatay' | 'postre' | 'otro'

export interface Producto {
  id: number
  nombre: string
  descripcion: string | null
  categoria: Categoria
  precio_efectivo: number
  precio_transferencia: number
  activo: boolean
}

export interface ComponenteDePromo {
  producto_id: number | null
  categoria: Categoria | null
  cantidad: number
}

export interface Promo {
  id: number
  nombre: string
  descripcion: string // ej.: "2 x Muzzarella + 1 x Especial"
  precio_efectivo: number
  precio_transferencia: number | null // null: solo en efectivo
  activo: boolean
  componentes: ComponenteDePromo[]
}

/** Los productos (el empleado recibe solo los activos; el administrador, todos). */
export function listarProductos(): Promise<Producto[]> {
  return api.obtener<Producto[]>('/productos')
}

/** Las promos (el empleado recibe solo las activas; el administrador, todas). */
export function listarPromos(): Promise<Promo[]> {
  return api.obtener<Promo[]>('/promos')
}
