/* Reglas de los pedidos por cobrar (puras: sin API ni pantalla, se prueban solas). */
import type { Producto } from '@/servicios/catalogo'
import type { ItemDePedido, Pedido } from '@/servicios/pedidos'

import { resumirLineas } from './historial'

/** El nombre de un ítem guardado (los productos se buscan en la carta, por su número). */
export function nombreDelItem(item: ItemDePedido, nombres: Map<number, string>): string {
  if (item.tipo === 'libre') return item.nombre ?? 'Ítem libre'
  const nombre = (id: number | null) => (id === null ? undefined : nombres.get(id)) ?? '¿?'
  if (item.tipo === 'miti_miti')
    return `Miti miti: ${nombre(item.producto_id)} / ${nombre(item.segundo_producto_id)}`
  return nombre(item.producto_id)
}

/** Lo que lleva el pedido en una línea, ej.: "2 Muzzarella · Piedra, 6 Carne y 1 más". */
export function resumirPedido(pedido: Pedido, carta: Producto[]): string {
  const nombres = new Map(carta.map((p) => [p.id, p.nombre]))
  return resumirLineas(
    pedido.items.map((item) => ({
      nombre: nombreDelItem(item, nombres),
      forma: item.forma,
      cantidad: item.cantidad,
    })),
  )
}
