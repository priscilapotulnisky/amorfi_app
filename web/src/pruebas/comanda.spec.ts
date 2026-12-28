import { describe, expect, it } from 'vitest'

import type { Producto } from '@/servicios/catalogo'
import type { Pedido } from '@/servicios/pedidos'
import type { Venta } from '@/servicios/ventas'
import { comandaDePedido, comandaDeVenta } from '@/utilidades/comanda'

const CARTA = [
  { id: 1, nombre: 'Muzzarella', categoria: 'pizza' },
  { id: 2, nombre: 'Cantimpalo', categoria: 'pizza' },
  { id: 3, nombre: 'Cantimpalo', categoria: 'empanada_comun' },
  { id: 4, nombre: 'Bondiola', categoria: 'empanada_especial' },
  { id: 5, nombre: 'Fatay', categoria: 'fatay' },
  { id: 6, nombre: 'Flan', categoria: 'postre' },
  { id: 7, nombre: 'Coca', categoria: 'otro' },
] as Producto[]

describe('comandaDeVenta', () => {
  it('separa la pizza y la empanada que se llaman igual, en grupos con el orden de la carta', () => {
    const venta = {
      id: 2,
      creada_en: '2026-12-26T04:15:00Z',
      cliente: 'Juan',
      nota: 'sin aceitunas',
      items: [
        { tipo: 'producto', producto_id: 3, nombre: 'Cantimpalo', forma: null, cantidad: 3 },
        { tipo: 'producto', producto_id: 2, nombre: 'Cantimpalo', forma: 'piedra', cantidad: 1 },
      ],
    } as Venta

    expect(comandaDeVenta(venta, CARTA)).toEqual({
      titulo: 'VENTA #2',
      momento: '2026-12-26T04:15:00Z',
      cliente: 'Juan',
      nota: 'sin aceitunas',
      grupos: [
        { titulo: 'PIZZAS', renglones: [{ cantidad: 1, nombre: 'Cantimpalo · Piedra' }] },
        { titulo: 'EMPANADAS', renglones: [{ cantidad: 3, nombre: 'Cantimpalo' }] },
      ],
    })
  })

  it('el miti miti va con las pizzas; los ítems libres y lo que no está en la carta, en Otros', () => {
    const venta = {
      id: 3,
      creada_en: '2026-12-26T04:15:00Z',
      cliente: null,
      nota: null,
      items: [
        { tipo: 'libre', producto_id: null, nombre: 'Baño', forma: null, cantidad: 1 },
        { tipo: 'producto', producto_id: 99, nombre: 'Vieja', forma: null, cantidad: 1 },
        { tipo: 'producto', producto_id: 7, nombre: 'Coca', forma: null, cantidad: 2 },
        {
          tipo: 'miti_miti',
          producto_id: 1,
          nombre: 'Miti miti: Muzzarella / Cantimpalo',
          forma: 'molde',
          cantidad: 1,
        },
      ],
    } as Venta

    expect(comandaDeVenta(venta, CARTA).grupos).toEqual([
      {
        titulo: 'PIZZAS',
        renglones: [{ cantidad: 1, nombre: 'Miti miti: Muzzarella / Cantimpalo · Molde' }],
      },
      {
        titulo: 'OTROS',
        renglones: [
          { cantidad: 1, nombre: 'Baño' },
          { cantidad: 1, nombre: 'Vieja' },
          { cantidad: 2, nombre: 'Coca' },
        ],
      },
    ])
  })
})

describe('comandaDePedido', () => {
  const item = { id: 1, segundo_producto_id: null, nombre: null, precio: null, forma: null }

  it('busca los nombres y las categorías en la carta (comunes y especiales juntas)', () => {
    const pedido = {
      id: 5,
      creado_en: '2026-12-27T22:00:00Z',
      cliente: null,
      nota: null,
      items: [
        { ...item, tipo: 'producto', producto_id: 6, cantidad: 1 },
        { ...item, tipo: 'producto', producto_id: 4, cantidad: 2 },
        { ...item, tipo: 'producto', producto_id: 5, cantidad: 3 },
        { ...item, tipo: 'producto', producto_id: 3, cantidad: 4 },
        {
          ...item,
          tipo: 'miti_miti',
          producto_id: 2,
          segundo_producto_id: 1,
          forma: 'piedra',
          cantidad: 1,
        },
      ],
    } as Pedido

    const comanda = comandaDePedido(pedido, CARTA)

    expect(comanda.titulo).toBe('PEDIDO #5')
    expect(comanda.grupos).toEqual([
      {
        titulo: 'PIZZAS',
        renglones: [{ cantidad: 1, nombre: 'Miti miti: Cantimpalo / Muzzarella · Piedra' }],
      },
      {
        titulo: 'EMPANADAS',
        renglones: [
          { cantidad: 2, nombre: 'Bondiola' },
          { cantidad: 4, nombre: 'Cantimpalo' },
        ],
      },
      { titulo: 'FATAY', renglones: [{ cantidad: 3, nombre: 'Fatay' }] },
      { titulo: 'POSTRES', renglones: [{ cantidad: 1, nombre: 'Flan' }] },
    ])
  })

  it('un producto que no está en la carta sale igual, en Otros (con signos de pregunta)', () => {
    const pedido = {
      id: 6,
      creado_en: '2026-12-27T22:00:00Z',
      cliente: 'Ana',
      nota: null,
      items: [{ ...item, tipo: 'producto', producto_id: 99, cantidad: 1 }],
    } as Pedido

    expect(comandaDePedido(pedido, CARTA).grupos).toEqual([
      { titulo: 'OTROS', renglones: [{ cantidad: 1, nombre: '¿?' }] },
    ])
  })
})
