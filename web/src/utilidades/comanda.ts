/*
  La comanda para la cocina (puras: sin API ni pantalla, se prueban solas): qué hay que
  armar, sin precios, agrupado por categoría (hay productos que se llaman igual en distintas
  categorías, ej.: pizza y empanada de Cantimpalo). Sale de una venta cobrada o de un
  pedido por cobrar.
*/
import type { Categoria, Producto } from '@/servicios/catalogo'
import type { Pedido } from '@/servicios/pedidos'
import type { FormaDePizza, ItemPedido, Venta } from '@/servicios/ventas'

import { nombreConForma } from './carta'
import { nombreDelItem } from './pedidos'

/** Un renglón: cuántos y qué (con la forma, si es una pizza: "Muzzarella · Piedra"). */
export interface RenglonDeComanda {
  cantidad: number
  nombre: string
}

/** Un grupo de la comanda: "PIZZAS", "EMPANADAS"… con sus renglones. */
export interface GrupoDeComanda {
  titulo: string
  renglones: RenglonDeComanda[]
}

export interface Comanda {
  titulo: string // "PEDIDO #5" o "VENTA #12"
  momento: string // cuándo se tomó (ISO, como lo manda la API)
  cliente: string | null
  nota: string | null
  grupos: GrupoDeComanda[] // en el orden de la carta, solo los que tienen algo
}

// Los grupos en el orden de la carta. Las empanadas comunes y especiales van juntas (se
// arman en el mismo lugar). En "Otros" van las bebidas, los ítems libres y lo que ya no
// está en la carta.
const GRUPOS: { titulo: string; categorias: Categoria[] }[] = [
  { titulo: 'PIZZAS', categorias: ['pizza'] },
  { titulo: 'EMPANADAS', categorias: ['empanada_comun', 'empanada_especial'] },
  { titulo: 'FATAY', categorias: ['fatay'] },
  { titulo: 'POSTRES', categorias: ['postre'] },
  { titulo: 'OTROS', categorias: ['otro'] },
]
const OTROS = GRUPOS.length - 1

/** Lo que hace falta de cada ítem para ubicarlo en la comanda. */
interface ItemParaLaComanda {
  tipo: ItemPedido['tipo']
  producto_id: number | null
  nombre: string
  forma: FormaDePizza | null
  cantidad: number
}

/** Reparte los ítems en los grupos, respetando su orden dentro de cada grupo. */
function agrupar(items: ItemParaLaComanda[], carta: Producto[]): GrupoDeComanda[] {
  const categorias = new Map(carta.map((p) => [p.id, p.categoria]))
  const renglones: RenglonDeComanda[][] = GRUPOS.map(() => [])
  for (const item of items) {
    const categoria: Categoria | undefined =
      item.tipo === 'miti_miti' ? 'pizza' : categorias.get(item.producto_id ?? -1)
    const indice = GRUPOS.findIndex((g) => categoria && g.categorias.includes(categoria))
    renglones[indice === -1 ? OTROS : indice]!.push({
      cantidad: item.cantidad,
      nombre: nombreConForma(item.nombre, item.forma),
    })
  }
  return GRUPOS.map((grupo, i) => ({ titulo: grupo.titulo, renglones: renglones[i]! })).filter(
    (grupo) => grupo.renglones.length > 0,
  )
}

/**
 * La comanda de una venta cobrada. Los ítems ya traen su nombre; la categoría se busca en
 * la carta.
 */
export function comandaDeVenta(venta: Venta, carta: Producto[]): Comanda {
  return {
    titulo: `VENTA #${venta.id}`,
    momento: venta.creada_en,
    cliente: venta.cliente,
    nota: venta.nota,
    grupos: agrupar(venta.items, carta),
  }
}

/**
 * La comanda de un pedido por cobrar. Sus ítems guardan solo el número de cada producto:
 * el nombre y la categoría se buscan en la carta (mejor con todos los productos, también
 * los desactivados).
 */
export function comandaDePedido(pedido: Pedido, carta: Producto[]): Comanda {
  const nombres = new Map(carta.map((p) => [p.id, p.nombre]))
  const items = pedido.items.map((item) => ({ ...item, nombre: nombreDelItem(item, nombres) }))
  return {
    titulo: `PEDIDO #${pedido.id}`,
    momento: pedido.creado_en,
    cliente: pedido.cliente,
    nota: pedido.nota,
    grupos: agrupar(items, carta),
  }
}
