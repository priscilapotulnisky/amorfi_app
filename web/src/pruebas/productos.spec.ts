import { describe, expect, it } from 'vitest'

import type { Producto } from '@/servicios/catalogo'
import {
  cambiosRespectoDe,
  categoriasPosibles,
  controlarProducto,
  datosNuevos,
  formularioDesde,
  formularioVacio,
  leerMonto,
  leerPrecio,
} from '@/utilidades/productos'

const MUZZA: Producto = {
  id: 1,
  nombre: 'Muzzarella',
  descripcion: 'salsa, muzzarella',
  categoria: 'pizza',
  precio_efectivo: 8000,
  precio_transferencia: 8500,
  activo: true,
}

describe('leer un precio', () => {
  it.each([
    ['8500', 8500],
    ['8.500', 8500],
    ['$ 8.500', 8500],
    [' 25000 ', 25000],
  ])('"%s" es %d', (texto, precio) => {
    expect(leerPrecio(texto)).toBe(precio)
  })

  it.each(['', '0', '-100', '85,50', 'ocho mil', '10000001'])('"%s" no vale', (texto) => {
    expect(leerPrecio(texto)).toBeNull()
  })
})

describe('controlar el formulario', () => {
  it('uno vacío marca todo lo obligatorio', () => {
    expect(Object.keys(controlarProducto(formularioVacio())).sort()).toEqual([
      'categoria',
      'nombre',
      'precioEfectivo',
      'precioTransferencia',
    ])
  })

  it('uno completo no tiene errores', () => {
    expect(controlarProducto(formularioDesde(MUZZA))).toEqual({})
  })

  it('un nombre de puros espacios no vale', () => {
    const formulario = { ...formularioDesde(MUZZA), nombre: '   ' }

    expect(controlarProducto(formulario).nombre).toBe('Escribí el nombre.')
  })
})

describe('lo que se manda a la API', () => {
  it('al crear: sin espacios de más, precios como números y sin descripción vacía', () => {
    const formulario = {
      ...formularioVacio(),
      nombre: '  Coca 1,5 L ',
      descripcion: '   ',
      categoria: 'otro' as const,
      precioEfectivo: '4.000',
      precioTransferencia: '4000',
    }

    expect(datosNuevos(formulario)).toEqual({
      nombre: 'Coca 1,5 L',
      descripcion: null,
      categoria: 'otro',
      precio_efectivo: 4000,
      precio_transferencia: 4000,
    })
  })

  it('al editar, solo lo que cambió', () => {
    const formulario = { ...formularioDesde(MUZZA), precioTransferencia: '9000', activo: false }

    expect(cambiosRespectoDe(MUZZA, formulario)).toEqual({
      precio_transferencia: 9000,
      activo: false,
    })
  })

  it('al editar, borrar la descripción manda ""', () => {
    const formulario = { ...formularioDesde(MUZZA), descripcion: '' }

    expect(cambiosRespectoDe(MUZZA, formulario)).toEqual({ descripcion: '' })
  })

  it('al editar, manda la categoría si cambió', () => {
    const atun: Producto = { ...MUZZA, nombre: 'Atún', categoria: 'empanada_comun' }
    const formulario = { ...formularioDesde(atun), categoria: 'empanada_especial' as const }

    expect(cambiosRespectoDe(atun, formulario)).toEqual({ categoria: 'empanada_especial' })
  })

  it('sin cambios, no hay nada que mandar', () => {
    expect(cambiosRespectoDe(MUZZA, formularioDesde(MUZZA))).toEqual({})
  })
})

describe('las categorías posibles al editar', () => {
  it('entre empanadas, fatay y postres se puede cambiar', () => {
    expect(categoriasPosibles('empanada_comun')).toEqual([
      'empanada_comun',
      'empanada_especial',
      'fatay',
      'postre',
    ])
  })

  it.each(['pizza', 'otro'] as const)('"%s" queda fija', (categoria) => {
    expect(categoriasPosibles(categoria)).toEqual([categoria])
  })
})

describe('leerMonto', () => {
  it('acepta el cero (la caja puede arrancar sin plata)', () => {
    expect(leerMonto('0')).toBe(0)
    expect(leerMonto('$ 15.000')).toBe(15000)
  })

  it('rechaza lo que no es un monto', () => {
    expect(leerMonto('')).toBeNull()
    expect(leerMonto('-5')).toBeNull()
    expect(leerMonto('mil')).toBeNull()
  })
})
