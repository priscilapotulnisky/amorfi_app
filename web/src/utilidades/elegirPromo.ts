/*
  Reglas para elegir una promo en Vender (puras: sin API ni pantalla, se prueban solas).
  Elegir una promo no la "aplica": suma al pedido lo que lleva (cada pizza con su forma y
  los gustos de las empanadas) y la API detecta sola las promos, como siempre.
*/
import { conRecargoDeCredito } from '@/almacenes/pedido'
import type { Categoria, Producto, Promo } from '@/servicios/catalogo'
import type { FormaDePizza, MedioDePrecios } from '@/servicios/ventas'

/** Una pizza de la promo: se elige su forma. "numero" la distingue de las iguales (1, 2…). */
export interface PizzaDeLaPromo {
  clave: string
  producto: Producto
  numero: number
  deIguales: number // cuántas iguales hay (para mostrar "Muzzarella 2" solo si hay más de una)
}

/** Empanadas de cualquier gusto de una categoría (ej.: 6 comunes, gustos mezclados). */
export interface GustosDeLaPromo {
  categoria: Categoria
  cantidad: number
  opciones: Producto[] // los gustos que se pueden elegir, por nombre
}

/** Un producto puntual que no es pizza (no hay nada que elegir). */
export interface FijoDeLaPromo {
  producto: Producto
  cantidad: number
}

/** Lo que hay que completar de una promo para sumarla al pedido. */
export interface PromoParaElegir {
  promo: Promo
  pizzas: PizzaDeLaPromo[]
  gustos: GustosDeLaPromo[]
  fijos: FijoDeLaPromo[]
}

/** Lo elegido: la forma de cada pizza (por su clave) y cuántas de cada gusto (por producto). */
export interface EleccionDePromo {
  formas: Record<string, FormaDePizza | undefined>
  gustos: Record<number, number | undefined>
}

/** Una cosa para sumar al pedido. */
export interface ParaSumar {
  producto: Producto
  forma: FormaDePizza | null
  cantidad: number
}

/**
 * Lo que hay que completar de la promo, con los productos de la carta (solo los activos).
 * Si lleva un producto que no está, o una categoría sin ningún gusto, no se puede armar: null.
 */
export function promoParaElegir(promo: Promo, carta: Producto[]): PromoParaElegir | null {
  const porId = new Map(carta.map((p) => [p.id, p]))
  const pizzas: PizzaDeLaPromo[] = []
  const fijos: FijoDeLaPromo[] = []
  const porCategoria = new Map<Categoria, number>()

  for (const componente of promo.componentes) {
    if (componente.categoria) {
      const antes = porCategoria.get(componente.categoria) ?? 0
      porCategoria.set(componente.categoria, antes + componente.cantidad)
      continue
    }
    const producto = porId.get(componente.producto_id ?? -1)
    if (!producto) return null
    if (producto.categoria !== 'pizza') {
      fijos.push({ producto, cantidad: componente.cantidad })
      continue
    }
    const yaHabia = pizzas.filter((p) => p.producto.id === producto.id).length
    for (let i = 1; i <= componente.cantidad; i++) {
      const numero = yaHabia + i
      pizzas.push({ clave: `${producto.id}-${numero}`, producto, numero, deIguales: 0 })
    }
  }
  for (const pizza of pizzas) {
    pizza.deIguales = pizzas.filter((p) => p.producto.id === pizza.producto.id).length
  }

  const gustos: GustosDeLaPromo[] = []
  for (const [categoria, cantidad] of porCategoria) {
    const opciones = carta
      .filter((p) => p.categoria === categoria)
      .sort((a, b) => a.nombre.localeCompare(b.nombre, 'es'))
    if (opciones.length === 0) return null
    gustos.push({ categoria, cantidad, opciones })
  }
  return { promo, pizzas, gustos, fijos }
}

/**
 * Cuánto sale la promo con esos precios (crédito: transferencia + 10%), o null si con ese
 * medio no vale (como la docena por transferencia: ahí se cobran sueltas).
 */
export function precioDePromo(promo: Promo, medio: MedioDePrecios): number | null {
  if (medio === 'efectivo') return promo.precio_efectivo
  if (promo.precio_transferencia === null) return null
  return medio === 'credito'
    ? conRecargoDeCredito(promo.precio_transferencia)
    : promo.precio_transferencia
}

/** Una pizza en la ventana: "Muzzarella", o "Muzzarella 2" si hay más de una igual. */
export function nombreDePizza(pizza: PizzaDeLaPromo): string {
  return pizza.deIguales > 1 ? `${pizza.producto.nombre} ${pizza.numero}` : pizza.producto.nombre
}

/** Cuántas empanadas se eligieron de ese grupo. */
export function elegidasDe(grupo: GustosDeLaPromo, eleccion: EleccionDePromo): number {
  return grupo.opciones.reduce((total, p) => total + (eleccion.gustos[p.id] ?? 0), 0)
}

/** Lo que falta: pizzas sin forma y empanadas por elegir. Completa: los dos en 0. */
export function loQueFalta(armada: PromoParaElegir, eleccion: EleccionDePromo) {
  return {
    formas: armada.pizzas.filter((p) => !eleccion.formas[p.clave]).length,
    empanadas: armada.gustos.reduce(
      (total, grupo) => total + Math.max(grupo.cantidad - elegidasDe(grupo, eleccion), 0),
      0,
    ),
  }
}

/** Completa: cada pizza con su forma y en cada grupo, justo las empanadas que lleva. */
export function eleccionCompleta(armada: PromoParaElegir, eleccion: EleccionDePromo): boolean {
  return (
    armada.pizzas.every((p) => eleccion.formas[p.clave]) &&
    armada.gustos.every((grupo) => elegidasDe(grupo, eleccion) === grupo.cantidad)
  )
}

/**
 * Lo que se suma al pedido, en el orden de la promo: las pizzas iguales y de la misma forma
 * juntas, los productos fijos y los gustos elegidos. Vacío si la elección no está completa.
 */
export function loQueSeSuma(armada: PromoParaElegir, eleccion: EleccionDePromo): ParaSumar[] {
  if (!eleccionCompleta(armada, eleccion)) return []
  const resultado: ParaSumar[] = []
  const sumar = (producto: Producto, forma: FormaDePizza | null, cantidad: number) => {
    const igual = resultado.find((r) => r.producto.id === producto.id && r.forma === forma)
    if (igual) igual.cantidad += cantidad
    else resultado.push({ producto, forma, cantidad })
  }
  for (const pizza of armada.pizzas) sumar(pizza.producto, eleccion.formas[pizza.clave]!, 1)
  for (const fijo of armada.fijos) sumar(fijo.producto, null, fijo.cantidad)
  for (const grupo of armada.gustos) {
    for (const opcion of grupo.opciones) {
      const cantidad = eleccion.gustos[opcion.id] ?? 0
      if (cantidad > 0) sumar(opcion, null, cantidad)
    }
  }
  return resultado
}
