/* Pedidos por cobrar a la API: se anotan sin saber cómo van a pagar y se cobran después. */
import { api } from './api'
import type { FormaDePizza, ItemPedido, MedioDePrecios, Venta } from './ventas'

/** Un ítem guardado en el pedido (sin precio: se calcula al cobrar, salvo el del ítem libre). */
export interface ItemDePedido {
  id: number
  tipo: ItemPedido['tipo']
  producto_id: number | null
  segundo_producto_id: number | null
  nombre: string | null // solo el ítem libre
  precio: number | null // ídem
  forma: FormaDePizza | null
  cantidad: number
}

/** Un pedido: pendiente, cobrado (con su venta) o cancelado. */
export interface Pedido {
  id: number
  creado_en: string
  usuario_id: number
  cliente: string | null
  nota: string | null
  pendiente: boolean
  cobrado_en: string | null
  venta_id: number | null
  cancelado_en: string | null
  items: ItemDePedido[]
}

/** Lo que se manda al guardar o editar un pedido. */
export interface DatosDePedido {
  items: ItemPedido[]
  cliente: string | null
  nota: string | null
}

/** Cómo se cobra: los mismos datos de una venta, menos los ítems, el cliente y la nota. */
export interface DatosDeCobro {
  medio_de_precios: MedioDePrecios
  pagado_efectivo: number
  pagado_transferencia: number
  pagado_credito: number
  descuento: number
}

/** Los pedidos que faltan cobrar, del más viejo al más nuevo. */
export function listarPedidosPendientes(): Promise<Pedido[]> {
  return api.obtener<Pedido[]>('/pedidos')
}

/** Guarda un pedido sin cobrarlo (el stock se descuenta ya; no hace falta caja abierta). */
export function guardarPedido(datos: DatosDePedido): Promise<Pedido> {
  return api.crear<Pedido>('/pedidos', datos)
}

/** Reemplaza los ítems, el cliente y la nota de un pedido pendiente. */
export function editarPedido(id: number, datos: DatosDePedido): Promise<Pedido> {
  return api.reemplazar<Pedido>(`/pedidos/${id}`, datos)
}

/** Cancela un pedido pendiente: su stock vuelve. */
export function cancelarPedido(id: number): Promise<Pedido> {
  return api.crear<Pedido>(`/pedidos/${id}/cancelar`)
}

/** Cobra un pedido pendiente: se vuelve una venta de la caja abierta. */
export function cobrarPedido(
  id: number,
  cobro: DatosDeCobro,
): Promise<{ pedido: Pedido; venta: Venta }> {
  return api.crear<{ pedido: Pedido; venta: Venta }>(`/pedidos/${id}/cobrar`, cobro)
}
