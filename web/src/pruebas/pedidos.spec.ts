import { afterEach, describe, expect, it, vi } from 'vitest'

import { ErrorDeApi } from '@/servicios/api'
import {
  cancelarPedido,
  cobrarPedido,
  editarPedido,
  guardarPedido,
  listarPedidosPendientes,
  type DatosDePedido,
} from '@/servicios/pedidos'

import type { Producto } from '@/servicios/catalogo'
import { resumirPedido } from '@/utilidades/pedidos'

import { errorDeApi, llamada, respuesta, simularFetch } from './ayudantes'

const PEDIDO = {
  id: 7,
  creado_en: '2026-12-26T21:00:00Z',
  usuario_id: 1,
  cliente: 'Juan',
  nota: null,
  pendiente: true,
  cobrado_en: null,
  venta_id: null,
  cancelado_en: null,
  items: [],
}

const DATOS: DatosDePedido = {
  items: [{ tipo: 'producto', producto_id: 3, cantidad: 2 }],
  cliente: 'Juan',
  nota: null,
}

afterEach(() => vi.unstubAllGlobals())

describe('servicio de pedidos', () => {
  it('lista los pendientes', async () => {
    const fetch = simularFetch(respuesta(200, [PEDIDO]))

    expect(await listarPedidosPendientes()).toEqual([PEDIDO])
    expect(llamada(fetch, 0)).toMatchObject({ metodo: 'GET', direccion: '/api/pedidos' })
  })

  it('guarda y edita con los mismos datos', async () => {
    const fetch = simularFetch(respuesta(201, PEDIDO), respuesta(200, PEDIDO))

    await guardarPedido(DATOS)
    await editarPedido(7, DATOS)

    expect(llamada(fetch, 0)).toMatchObject({
      metodo: 'POST',
      direccion: '/api/pedidos',
      cuerpo: DATOS,
    })
    expect(llamada(fetch, 1)).toMatchObject({
      metodo: 'PUT',
      direccion: '/api/pedidos/7',
      cuerpo: DATOS,
    })
  })

  it('cancela y cobra', async () => {
    const cobro = {
      medio_de_precios: 'efectivo' as const,
      pagado_efectivo: 4400,
      pagado_transferencia: 0,
      pagado_credito: 0,
      descuento: 0,
    }
    const fetch = simularFetch(
      respuesta(200, { ...PEDIDO, pendiente: false }),
      respuesta(201, { pedido: PEDIDO, venta: { id: 9 } }),
    )

    await cancelarPedido(7)
    const cobrado = await cobrarPedido(7, cobro)

    expect(llamada(fetch, 0)).toMatchObject({
      metodo: 'POST',
      direccion: '/api/pedidos/7/cancelar',
    })
    expect(llamada(fetch, 1)).toMatchObject({
      metodo: 'POST',
      direccion: '/api/pedidos/7/cobrar',
      cuerpo: cobro,
    })
    expect(cobrado.venta.id).toBe(9)
  })

  it('los errores de la API llegan con su código', async () => {
    simularFetch(errorDeApi(409, 'pedido_cerrado', 'Ese pedido ya se cobró.'))

    const error = await cobrarPedido(7, {
      medio_de_precios: 'efectivo',
      pagado_efectivo: 0,
      pagado_transferencia: 0,
      pagado_credito: 0,
      descuento: 0,
    }).catch((e: unknown) => e)

    expect(error).toBeInstanceOf(ErrorDeApi)
    expect((error as ErrorDeApi).codigo).toBe('pedido_cerrado')
  })
})

describe('resumirPedido', () => {
  const CARTA = [
    { id: 1, nombre: 'Muzzarella' },
    { id: 2, nombre: 'Especial' },
    { id: 3, nombre: 'Carne' },
  ] as Producto[]
  const item = { id: 1, segundo_producto_id: null, nombre: null, precio: null, forma: null }

  it('nombra cada ítem con su cantidad y su forma', () => {
    const pedido = {
      ...PEDIDO,
      items: [
        {
          ...item,
          tipo: 'producto' as const,
          producto_id: 1,
          forma: 'piedra' as const,
          cantidad: 2,
        },
        {
          ...item,
          tipo: 'miti_miti' as const,
          producto_id: 2,
          segundo_producto_id: 1,
          forma: 'molde' as const,
          cantidad: 1,
        },
        {
          ...item,
          tipo: 'libre' as const,
          producto_id: null,
          nombre: 'Baño',
          precio: 500,
          cantidad: 1,
        },
        { ...item, tipo: 'producto' as const, producto_id: 3, cantidad: 6 },
      ],
    }

    expect(resumirPedido(pedido, CARTA)).toBe(
      '2 Muzzarella · Piedra, Miti miti: Especial / Muzzarella · Molde, Baño y 1 más',
    )
  })
})
