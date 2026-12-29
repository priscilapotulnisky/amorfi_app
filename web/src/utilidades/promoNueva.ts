/* Reglas del formulario para crear una promo (puras: sin API ni pantalla, se prueban solas). */
import type {
  Categoria,
  ComponenteDePromo,
  DatosDePromoNueva,
  Producto,
} from '@/servicios/catalogo'

import { CATEGORIAS } from './carta'
import { LARGO_MAXIMO_NOMBRE, leerPrecio } from './productos'
import { controlarPromo } from './promos'

// Los mismos topes que controla la API.
export const RENGLONES_MAXIMOS = 20
const CANTIDAD_MAXIMA = 1000
const MINIMO_DE_UNIDADES = 2

/** En una promo van con el producto puntual; las demás categorías, por cantidad y a gusto. */
const CATEGORIAS_PUNTUALES: Categoria[] = ['pizza', 'otro']

/** Algo que se puede poner en la promo: un producto o una categoría a gusto. */
export interface OpcionDePromo {
  valor: string // lo que guarda el selector, ej.: "producto-1" o "categoria-postre"
  nombre: string
  producto_id: number | null
  categoria: Categoria | null
  // Cuánto sale una unidad suelta: la más barata y la más cara (iguales en un producto).
  efectivo: Rango
  transferencia: Rango
}

export interface Rango {
  minimo: number
  maximo: number
}

export interface GrupoDeOpciones {
  nombre: string
  opciones: OpcionDePromo[]
}

/** Un renglón de "qué lleva". El número lo distingue de los demás al agregar y sacar. */
export interface Renglon {
  numero: number
  valor: string // el de la opción elegida, o "" si todavía no se eligió
  cantidad: string
}

export interface FormularioDePromoNueva {
  nombre: string
  precioEfectivo: string
  porTransferencia: boolean // false: vale solo en efectivo
  precioTransferencia: string
  renglones: Renglon[]
}

export interface ErroresDePromoNueva {
  nombre?: string
  precioEfectivo?: string
  precioTransferencia?: string
  lleva?: string
}

export function promoVacia(): FormularioDePromoNueva {
  return {
    nombre: '',
    precioEfectivo: '',
    porTransferencia: true,
    precioTransferencia: '',
    renglones: [{ numero: 1, valor: '', cantidad: '1' }],
  }
}

function rango(precios: number[]): Rango {
  return { minimo: Math.min(...precios), maximo: Math.max(...precios) }
}

/** Lo que se puede elegir, con los productos activos de la carta y en su mismo orden. */
export function opcionesDePromo(carta: Producto[]): GrupoDeOpciones[] {
  const activos = carta.filter((p) => p.activo)
  const de = (categoria: Categoria) => activos.filter((p) => p.categoria === categoria)

  const puntuales = CATEGORIAS.filter((c) => CATEGORIAS_PUNTUALES.includes(c.categoria)).map(
    ({ categoria, nombre }) => ({
      nombre,
      opciones: de(categoria)
        .sort((a, b) => a.nombre.localeCompare(b.nombre, 'es'))
        .map((p) => ({
          valor: `producto-${p.id}`,
          nombre: p.nombre,
          producto_id: p.id,
          categoria: null,
          efectivo: rango([p.precio_efectivo]),
          transferencia: rango([p.precio_transferencia]),
        })),
    }),
  )
  const aGusto = {
    nombre: 'A gusto (se elige al vender)',
    opciones: CATEGORIAS.filter(
      (c) => !CATEGORIAS_PUNTUALES.includes(c.categoria) && de(c.categoria).length > 0,
    ).map(({ categoria, nombre }) => ({
      valor: `categoria-${categoria}`,
      nombre,
      producto_id: null,
      categoria,
      efectivo: rango(de(categoria).map((p) => p.precio_efectivo)),
      transferencia: rango(de(categoria).map((p) => p.precio_transferencia)),
    })),
  }
  return [...puntuales, aGusto].filter((grupo) => grupo.opciones.length > 0)
}

/** Una cantidad escrita como número entero, o null si no vale. */
function leerCantidad(texto: string): number | null {
  if (!/^\d+$/.test(texto.trim())) return null
  const cantidad = Number(texto)
  return cantidad >= 1 && cantidad <= CANTIDAD_MAXIMA ? cantidad : null
}

/** Cada renglón con su opción y su cantidad, o null si a alguno le falta algo. */
function leerRenglones(renglones: Renglon[], grupos: GrupoDeOpciones[]) {
  const opciones = new Map(grupos.flatMap((g) => g.opciones).map((o) => [o.valor, o]))
  const leidos: { opcion: OpcionDePromo; cantidad: number }[] = []
  for (const renglon of renglones) {
    const opcion = opciones.get(renglon.valor)
    const cantidad = leerCantidad(renglon.cantidad)
    if (!opcion || cantidad === null) return null
    leidos.push({ opcion, cantidad })
  }
  return leidos
}

/** Controla el formulario. Devuelve los errores por campo (vacío si está todo bien). */
export function controlarPromoNueva(
  formulario: FormularioDePromoNueva,
  grupos: GrupoDeOpciones[],
): ErroresDePromoNueva {
  const errores: ErroresDePromoNueva = controlarPromo({ ...formulario, activo: true })
  const nombre = formulario.nombre.trim()
  if (!nombre) errores.nombre = 'Escribí el nombre.'
  else if (nombre.length > LARGO_MAXIMO_NOMBRE)
    errores.nombre = `Hasta ${LARGO_MAXIMO_NOMBRE} letras.`

  const leidos = leerRenglones(formulario.renglones, grupos)
  if (leidos === null)
    errores.lleva = 'En cada renglón, elegí qué lleva y la cantidad (ej.: 2). Si sobra, sacalo.'
  else if (leidos.reduce((total, r) => total + r.cantidad, 0) < MINIMO_DE_UNIDADES)
    errores.lleva = `La promo tiene que llevar al menos ${MINIMO_DE_UNIDADES} cosas.`
  return errores
}

/** Los datos para crear la promo. Solo con un formulario ya controlado. */
export function datosDePromoNueva(
  formulario: FormularioDePromoNueva,
  grupos: GrupoDeOpciones[],
): DatosDePromoNueva {
  const componentes: ComponenteDePromo[] = leerRenglones(formulario.renglones, grupos)!.map(
    ({ opcion, cantidad }) => ({
      producto_id: opcion.producto_id,
      categoria: opcion.categoria,
      cantidad,
    }),
  )
  return {
    nombre: formulario.nombre.trim(),
    precio_efectivo: leerPrecio(formulario.precioEfectivo)!,
    precio_transferencia: formulario.porTransferencia
      ? leerPrecio(formulario.precioTransferencia)!
      : null,
    componentes,
  }
}

/**
 * Cuánto sale suelto lo que lleva la promo (sin otras promos), o null si falta completar
 * algo. Es un rango porque los gustos de una categoría pueden tener precios distintos.
 */
export function precioSuelto(
  renglones: Renglon[],
  grupos: GrupoDeOpciones[],
  medio: 'efectivo' | 'transferencia',
): Rango | null {
  const leidos = leerRenglones(renglones, grupos)
  if (!leidos?.length) return null
  const sumar = (cual: keyof Rango) =>
    leidos.reduce((total, r) => total + r.opcion[medio][cual] * r.cantidad, 0)
  return { minimo: sumar('minimo'), maximo: sumar('maximo') }
}

/** La promo no baja el precio ni con los gustos más caros: se crearía, pero nunca se aplicaría. */
export function nuncaConviene(precioEscrito: string, suelto: Rango | null): boolean {
  const precio = leerPrecio(precioEscrito)
  return precio !== null && suelto !== null && precio >= suelto.maximo
}
