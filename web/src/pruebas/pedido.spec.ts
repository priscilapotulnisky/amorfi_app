import { beforeEach, describe, expect, it } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

import { precioSegunMedio, usePedido } from '@/almacenes/pedido'
import type { Producto } from '@/servicios/catalogo'

const MUZZA: Producto = {
  id: 1,
  nombre: 'Muzzarella',
  descripcion: null,
  categoria: 'pizza',
  precio_efectivo: 8000,
  precio_transferencia: 8500,
  activo: true,
}
const CARNE: Producto = { ...MUZZA, id: 2, nombre: 'Carne', categoria: 'empanada_comun' }

beforeEach(() => {
  setActivePinia(createPinia())
})

describe('el pedido', () => {
  it('arranca vacío y en efectivo', () => {
    const pedido = usePedido()
    expect(pedido.vacio).toBe(true)
    expect(pedido.medio).toBe('efectivo')
  })

  it('sumar el mismo producto aumenta su cantidad (no repite la línea)', () => {
    const pedido = usePedido()
    pedido.sumar(MUZZA)
    pedido.sumar(CARNE)
    pedido.sumar(MUZZA)

    expect(pedido.itemsParaLaApi).toEqual([
      { tipo: 'producto', producto_id: 1, cantidad: 2 },
      { tipo: 'producto', producto_id: 2, cantidad: 1 },
    ])
    expect(pedido.unidadesDe(1)).toBe(2)
    expect(pedido.unidadesDe(99)).toBe(0)
  })

  it('restar la última unidad saca el producto', () => {
    const pedido = usePedido()
    pedido.sumar(MUZZA)
    pedido.sumar(MUZZA)

    pedido.restar(1)
    expect(pedido.unidadesDe(1)).toBe(1)
    pedido.restar(1)
    expect(pedido.vacio).toBe(true)
  })

  it('quitar y vaciar', () => {
    const pedido = usePedido()
    pedido.sumar(MUZZA)
    pedido.sumar(CARNE)

    pedido.quitar(1)
    expect(pedido.lineas.map((l) => l.producto.nombre)).toEqual(['Carne'])
    pedido.vaciar()
    expect(pedido.vacio).toBe(true)
  })

  it('el precio depende del medio', () => {
    expect(precioSegunMedio(MUZZA, 'efectivo')).toBe(8000)
    expect(precioSegunMedio(MUZZA, 'transferencia')).toBe(8500)
  })
})
