/* Reglas del formulario de productos (puras: sin API ni pantalla, se prueban solas). */
import type {
  CambiosDeProducto,
  Categoria,
  DatosDeProductoNuevo,
  Producto,
} from '@/servicios/catalogo'

// Los mismos topes que controla la API.
export const LARGO_MAXIMO_NOMBRE = 100
export const LARGO_MAXIMO_DESCRIPCION = 300
export const PRECIO_MAXIMO = 10_000_000

/**
 * Las categorías entre las que se puede cambiar un producto (las mismas que controla la API).
 * Las pizzas y "otros" quedan fijas: no llevan stock, y las pizzas tienen piedra o molde.
 */
const CATEGORIAS_INTERCAMBIABLES: Categoria[] = [
  'empanada_comun',
  'empanada_especial',
  'fatay',
  'postre',
]

/** Las categorías que puede tener un producto que ya existe (solo la suya: no se cambia). */
export function categoriasPosibles(actual: Categoria): Categoria[] {
  return CATEGORIAS_INTERCAMBIABLES.includes(actual) ? CATEGORIAS_INTERCAMBIABLES : [actual]
}

/** Lo que tiene el formulario: todo texto, tal como lo escribió la persona. */
export interface FormularioDeProducto {
  nombre: string
  descripcion: string
  categoria: Categoria | ''
  precioEfectivo: string
  precioTransferencia: string
  activo: boolean
}

export type ErroresDeProducto = Partial<Record<keyof FormularioDeProducto, string>>

export function formularioVacio(): FormularioDeProducto {
  return {
    nombre: '',
    descripcion: '',
    categoria: '',
    precioEfectivo: '',
    precioTransferencia: '',
    activo: true,
  }
}

export function formularioDesde(producto: Producto): FormularioDeProducto {
  return {
    nombre: producto.nombre,
    descripcion: producto.descripcion ?? '',
    categoria: producto.categoria,
    precioEfectivo: String(producto.precio_efectivo),
    precioTransferencia: String(producto.precio_transferencia),
    activo: producto.activo,
  }
}

/**
 * Un monto escrito ("8500", "8.500" o "$ 8.500") como número entero, o null si no vale.
 * Puede ser cero (ej.: la caja que arranca sin plata en Mercado Pago).
 */
export function leerMonto(texto: string): number | null {
  const limpio = texto.replace(/[$\s.]/g, '')
  if (!/^\d+$/.test(limpio)) return null
  const monto = Number(limpio)
  return monto <= PRECIO_MAXIMO ? monto : null
}

/** Un precio escrito como número entero, o null si no vale (como un monto, pero mayor que cero). */
export function leerPrecio(texto: string): number | null {
  const precio = leerMonto(texto)
  return precio !== null && precio > 0 ? precio : null
}

/** Controla el formulario. Devuelve los errores por campo (vacío si está todo bien). */
export function controlarProducto(formulario: FormularioDeProducto): ErroresDeProducto {
  const errores: ErroresDeProducto = {}
  const nombre = formulario.nombre.trim()
  if (!nombre) errores.nombre = 'Escribí el nombre.'
  else if (nombre.length > LARGO_MAXIMO_NOMBRE)
    errores.nombre = `Hasta ${LARGO_MAXIMO_NOMBRE} letras.`
  if (formulario.descripcion.trim().length > LARGO_MAXIMO_DESCRIPCION)
    errores.descripcion = `Hasta ${LARGO_MAXIMO_DESCRIPCION} letras.`
  if (!formulario.categoria) errores.categoria = 'Elegí la categoría.'

  const mensajeDePrecio = 'Un precio en pesos, sin centavos (ej.: 8500).'
  if (leerPrecio(formulario.precioEfectivo) === null) errores.precioEfectivo = mensajeDePrecio
  if (leerPrecio(formulario.precioTransferencia) === null)
    errores.precioTransferencia = mensajeDePrecio
  return errores
}

/** Los datos para crear el producto. Solo con un formulario ya controlado. */
export function datosNuevos(formulario: FormularioDeProducto): DatosDeProductoNuevo {
  return {
    nombre: formulario.nombre.trim(),
    descripcion: formulario.descripcion.trim() || null,
    categoria: formulario.categoria as Categoria,
    precio_efectivo: leerPrecio(formulario.precioEfectivo)!,
    precio_transferencia: leerPrecio(formulario.precioTransferencia)!,
  }
}

/** Solo lo que cambió respecto del producto. Solo con un formulario ya controlado. */
export function cambiosRespectoDe(
  producto: Producto,
  formulario: FormularioDeProducto,
): CambiosDeProducto {
  const nuevo = datosNuevos(formulario)
  const cambios: CambiosDeProducto = {}
  if (nuevo.nombre !== producto.nombre) cambios.nombre = nuevo.nombre
  if (nuevo.descripcion !== producto.descripcion) cambios.descripcion = nuevo.descripcion ?? ''
  if (nuevo.categoria !== producto.categoria) cambios.categoria = nuevo.categoria
  if (nuevo.precio_efectivo !== producto.precio_efectivo)
    cambios.precio_efectivo = nuevo.precio_efectivo
  if (nuevo.precio_transferencia !== producto.precio_transferencia)
    cambios.precio_transferencia = nuevo.precio_transferencia
  if (formulario.activo !== producto.activo) cambios.activo = formulario.activo
  return cambios
}
