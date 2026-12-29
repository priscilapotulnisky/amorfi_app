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

/** Lo necesario para crear un producto. */
export interface DatosDeProductoNuevo {
  nombre: string
  descripcion: string | null
  categoria: Categoria
  precio_efectivo: number
  precio_transferencia: number
}

/** Lo que se puede cambiar de un producto (solo se manda lo que cambia). */
export interface CambiosDeProducto {
  nombre?: string
  descripcion?: string // "" borra la descripción
  categoria?: Categoria // solo entre empanadas, fatay y postres
  precio_efectivo?: number
  precio_transferencia?: number
  activo?: boolean
}

/** Crea un producto (solo el administrador). */
export function crearProducto(datos: DatosDeProductoNuevo): Promise<Producto> {
  return api.crear<Producto>('/productos', datos)
}

/** Cambia los datos de un producto (solo el administrador). */
export function modificarProducto(id: number, cambios: CambiosDeProducto): Promise<Producto> {
  return api.modificar<Producto>(`/productos/${id}`, cambios)
}

/** Cambia el precio de todos los productos activos de una categoría (solo el administrador). */
export async function cambiarPreciosDeCategoria(
  categoria: Categoria,
  precio_efectivo: number,
  precio_transferencia: number,
): Promise<number> {
  const respuesta = await api.modificar<{ productos_actualizados: number }>('/productos/precios', {
    categoria,
    precio_efectivo,
    precio_transferencia,
  })
  return respuesta.productos_actualizados
}

/** Lo necesario para crear una promo. */
export interface DatosDePromoNueva {
  nombre: string
  precio_efectivo: number
  precio_transferencia: number | null // null: solo en efectivo
  componentes: ComponenteDePromo[]
}

/** Crea una promo (solo el administrador). */
export function crearPromo(datos: DatosDePromoNueva): Promise<Promo> {
  return api.crear<Promo>('/promos', datos)
}

/** Lo que se puede cambiar de una promo (solo se manda lo que cambia). */
export interface CambiosDePromo {
  precio_efectivo?: number
  precio_transferencia?: number | null // null: solo en efectivo
  activo?: boolean
}

/** Cambia los precios o el estado de una promo (solo el administrador). */
export function modificarPromo(id: number, cambios: CambiosDePromo): Promise<Promo> {
  return api.modificar<Promo>(`/promos/${id}`, cambios)
}
