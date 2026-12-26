import { beforeEach, describe, expect, it } from 'vitest'
import { createPinia, setActivePinia } from 'pinia'

import {
  conRecargoDeCredito,
  nombreDeLinea,
  precioSegunMedio,
  sinRecargoDeCredito,
  usePedido,
} from '@/almacenes/pedido'
import type { Producto } from '@/servicios/catalogo'
import type { Pedido } from '@/servicios/pedidos'
import type { Venta } from '@/servicios/ventas'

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

describe('un pedido por cobrar', () => {
  const GUARDADO: Pedido = {
    id: 7,
    creado_en: '2026-12-26T21:00:00Z',
    usuario_id: 1,
    cliente: 'Juan',
    nota: 'Pasa a las 21',
    pendiente: true,
    cobrado_en: null,
    venta_id: null,
    cancelado_en: null,
    items: [
      {
        id: 1,
        tipo: 'producto',
        producto_id: 1,
        segundo_producto_id: null,
        nombre: null,
        precio: null,
        forma: 'piedra',
        cantidad: 2,
      },
      {
        id: 2,
        tipo: 'producto',
        producto_id: 2,
        segundo_producto_id: null,
        nombre: null,
        precio: null,
        forma: null,
        cantidad: 6,
      },
      {
        id: 3,
        tipo: 'miti_miti',
        producto_id: 3,
        segundo_producto_id: 1,
        nombre: null,
        precio: null,
        forma: 'molde',
        cantidad: 1,
      },
      {
        id: 4,
        tipo: 'libre',
        producto_id: null,
        segundo_producto_id: null,
        nombre: 'Baño',
        precio: 500,
        cantidad: 1,
        forma: null,
      },
    ],
  }

  it('se carga con sus ítems, el cliente y la nota (y reemplaza lo que había)', () => {
    const pedido = usePedido()
    pedido.sumar(CARNE)
    pedido.descuentoEscrito = '1000'

    const faltan = pedido.cargarPedido(GUARDADO, [MUZZA, CARNE, ESPECIAL])

    expect(faltan).toBe(0)
    expect(pedido.pedidoGuardado).toBe(7)
    expect([pedido.cliente, pedido.nota, pedido.descuentoEscrito]).toEqual([
      'Juan',
      'Pasa a las 21',
      '',
    ])
    expect(pedido.itemsParaLaApi).toEqual([
      { tipo: 'producto', producto_id: 1, cantidad: 2, forma: 'piedra' },
      { tipo: 'producto', producto_id: 2, cantidad: 6 },
      { tipo: 'miti_miti', producto_id: 3, segundo_producto_id: 1, cantidad: 1, forma: 'molde' },
      { tipo: 'libre', nombre: 'Baño', precio: 500, cantidad: 1 },
    ])
  })

  it('lo que se suma después cae en las mismas líneas', () => {
    const pedido = usePedido()
    pedido.cargarPedido(GUARDADO, [MUZZA, CARNE, ESPECIAL])

    pedido.sumar(MUZZA, 'piedra')
    pedido.sumarMitiMiti(MUZZA, ESPECIAL, 'molde')
    pedido.sumarLibre('baño', 500)

    expect(pedido.lineas.map((l) => l.cantidad)).toEqual([3, 6, 2, 2])
  })

  it('los productos que ya no están en la carta quedan afuera', () => {
    const pedido = usePedido()

    const faltan = pedido.cargarPedido(GUARDADO, [MUZZA, CARNE])

    expect(faltan).toBe(1) // el miti miti con la Especial
    expect(pedido.lineas).toHaveLength(3)
  })

  it('al reiniciar deja de ser un pedido guardado', () => {
    const pedido = usePedido()
    pedido.cargarPedido(GUARDADO, [MUZZA, CARNE, ESPECIAL])

    pedido.reiniciar()

    expect(pedido.pedidoGuardado).toBeNull()
    expect(pedido.vacio).toBe(true)
  })
})

describe('corregir una venta', () => {
  it('sacarle el 10% del crédito es la cuenta al revés', () => {
    for (const precio of [500, 1234, 8500, 2201, 99999]) {
      expect(sinRecargoDeCredito(conRecargoDeCredito(precio))).toBe(precio)
    }
  })

  it('se carga con el medio, el descuento, el cliente y la nota', () => {
    const venta = {
      id: 9,
      medio_de_precios: 'credito',
      descuento: 1000,
      cliente: 'Juan',
      nota: null,
      items: [
        {
          id: 1,
          tipo: 'producto',
          producto_id: 1,
          segundo_producto_id: null,
          nombre: 'Muzzarella',
          forma: 'molde',
          cantidad: 1,
          precio_unitario: 9350,
          subtotal: 9350,
        },
        {
          id: 2,
          tipo: 'libre',
          producto_id: null,
          segundo_producto_id: null,
          nombre: 'Baño',
          forma: null,
          cantidad: 2,
          precio_unitario: 550,
          subtotal: 1100,
        },
      ],
    } as Venta
    const pedido = usePedido()
    pedido.sumar(CARNE)

    expect(pedido.cargarVenta(venta, [MUZZA])).toBe(0)

    expect(pedido.medio).toBe('credito')
    expect([pedido.descuentoEscrito, pedido.cliente, pedido.nota]).toEqual(['1000', 'Juan', ''])
    expect(pedido.pedidoGuardado).toBeNull()
    expect(pedido.itemsParaLaApi).toEqual([
      { tipo: 'producto', producto_id: 1, cantidad: 1, forma: 'molde' },
      // El ítem libre vuelve con su precio sin el recargo (el recargo se suma al cobrar).
      { tipo: 'libre', nombre: 'Baño', precio: 500, cantidad: 2 },
    ])
  })
})
