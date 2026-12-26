import { beforeEach, describe, expect, it } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

import { conRecargoDeCredito, nombreDeLinea, precioSegunMedio, usePedido } from '@/almacenes/pedido'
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
const ESPECIAL: Producto = { ...MUZZA, id: 3, nombre: 'Especial' }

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
    pedido.sumar(MUZZA, 'piedra')
    pedido.sumar(CARNE)
    pedido.sumar(MUZZA, 'piedra')

    expect(pedido.itemsParaLaApi).toEqual([
      { tipo: 'producto', producto_id: 1, cantidad: 2, forma: 'piedra' },
      { tipo: 'producto', producto_id: 2, cantidad: 1 },
    ])
    expect(pedido.unidadesDe(1)).toBe(2)
    expect(pedido.unidadesDe(99)).toBe(0)
  })

  it('la misma pizza a la piedra y al molde son dos líneas', () => {
    const pedido = usePedido()
    pedido.sumar(MUZZA, 'piedra')
    pedido.sumar(MUZZA, 'molde')
    pedido.sumar(MUZZA, 'molde')

    expect(pedido.lineas.map(nombreDeLinea)).toEqual(['Muzzarella · Piedra', 'Muzzarella · Molde'])
    expect(pedido.unidadesDe(1, 'piedra')).toBe(1)
    expect(pedido.unidadesDe(1, 'molde')).toBe(2)
    expect(pedido.unidadesDe(1)).toBe(3)
  })

  it('restar la última unidad saca el producto', () => {
    const pedido = usePedido()
    pedido.sumar(CARNE)
    pedido.sumar(CARNE)

    pedido.restar('producto-2')
    expect(pedido.unidadesDe(2)).toBe(1)
    pedido.restar('producto-2')
    expect(pedido.vacio).toBe(true)
  })

  it('quitar y vaciar', () => {
    const pedido = usePedido()
    pedido.sumar(MUZZA, 'piedra')
    pedido.sumar(CARNE)

    pedido.quitar('producto-1-piedra')
    expect(pedido.lineas.map(nombreDeLinea)).toEqual(['Carne'])
    pedido.vaciar()
    expect(pedido.vacio).toBe(true)
  })

  it('el precio depende del medio', () => {
    expect(precioSegunMedio(MUZZA, 'efectivo')).toBe(8000)
    expect(precioSegunMedio(MUZZA, 'transferencia')).toBe(8500)
    // Crédito: el de transferencia + 10%.
    expect(precioSegunMedio(MUZZA, 'credito')).toBe(9350)
  })

  it('el recargo del crédito es el 10%, redondeado al peso (como la API)', () => {
    expect(conRecargoDeCredito(2200)).toBe(2420)
    expect(conRecargoDeCredito(23500)).toBe(25850)
    expect(conRecargoDeCredito(15)).toBe(17) // 16,5 redondea hacia arriba
    expect(conRecargoDeCredito(14)).toBe(15) // 15,4 -> 15
  })
})

describe('miti miti e ítems libres', () => {
  it('el miti miti va a la API con las dos pizzas', () => {
    const pedido = usePedido()
    pedido.sumarMitiMiti(MUZZA, ESPECIAL, 'molde')

    expect(pedido.itemsParaLaApi).toEqual([
      { tipo: 'miti_miti', producto_id: 1, segundo_producto_id: 3, cantidad: 1, forma: 'molde' },
    ])
    expect(nombreDeLinea(pedido.lineas[0]!)).toBe('Miti miti: Muzzarella / Especial · Molde')
  })

  it('el mismo par en otro orden es la misma línea', () => {
    const pedido = usePedido()
    pedido.sumarMitiMiti(MUZZA, ESPECIAL, 'piedra')
    pedido.sumarMitiMiti(ESPECIAL, MUZZA, 'piedra')
    // Con otra forma, es otra línea.
    pedido.sumarMitiMiti(MUZZA, ESPECIAL, 'molde')

    expect(pedido.lineas).toHaveLength(2)
    expect(pedido.lineas[0]!.cantidad).toBe(2)
  })

  it('el miti miti no cuenta como unidades de las pizzas', () => {
    const pedido = usePedido()
    pedido.sumarMitiMiti(MUZZA, ESPECIAL, 'piedra')

    expect(pedido.unidadesDe(1)).toBe(0)
  })

  it('ítem libre: mismo nombre y precio suman; otro precio es otra línea', () => {
    const pedido = usePedido()
    pedido.sumarLibre('Baño ', 500)
    pedido.sumarLibre('baño', 500)
    pedido.sumarLibre('Baño', 700)

    expect(pedido.itemsParaLaApi).toEqual([
      { tipo: 'libre', nombre: 'Baño', precio: 500, cantidad: 2 },
      { tipo: 'libre', nombre: 'Baño', precio: 700, cantidad: 1 },
    ])
  })

  it('sumarUno y restar funcionan con cualquier línea', () => {
    const pedido = usePedido()
    pedido.sumarLibre('Baño', 500)
    const { clave } = pedido.lineas[0]!

    pedido.sumarUno(clave)
    expect(pedido.lineas[0]!.cantidad).toBe(2)
    pedido.restar(clave)
    pedido.restar(clave)
    expect(pedido.vacio).toBe(true)
  })
})
