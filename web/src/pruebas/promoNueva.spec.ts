import { describe, expect, it } from 'vitest'

import type { Categoria, Producto } from '@/servicios/catalogo'
import {
  controlarPromoNueva,
  datosDePromoNueva,
  nuncaConviene,
  opcionesDePromo,
  precioSuelto,
  promoVacia,
} from '@/utilidades/promoNueva'

function producto(id: number, nombre: string, categoria: Categoria, precio: number): Producto {
  return {
    id,
    nombre,
    descripcion: null,
    categoria,
    precio_efectivo: precio,
    precio_transferencia: precio + 500,
    activo: true,
  }
}

const GRUPOS = opcionesDePromo([
  producto(1, 'Muzzarella', 'pizza', 8000),
  producto(2, 'Especial', 'pizza', 9000),
  { ...producto(3, 'Vieja', 'pizza', 1000), activo: false },
  producto(4, 'Carne', 'empanada_comun', 2200),
  producto(5, 'Humita', 'empanada_comun', 2400),
  producto(6, 'Coca', 'otro', 4000),
])

const renglon = (numero: number, valor: string, cantidad: string) => ({ numero, valor, cantidad })

const COMPLETA = {
  ...promoVacia(),
  nombre: ' Finde ',
  precioEfectivo: '25.000',
  precioTransferencia: '26000',
  renglones: [renglon(1, 'producto-1', '2'), renglon(2, 'categoria-empanada_comun', '6')],
}

describe('crear una promo', () => {
  it('ofrece pizzas y otros de a uno, y lo demás a gusto (solo lo activo)', () => {
    expect(GRUPOS.map((g) => [g.nombre, g.opciones.map((o) => o.nombre)])).toEqual([
      ['Pizzas', ['Especial', 'Muzzarella']],
      ['Otros', ['Coca']],
      ['A gusto (se elige al vender)', ['Empanadas comunes']],
    ])
  })

  it('arma los datos para la API', () => {
    expect(controlarPromoNueva(COMPLETA, GRUPOS)).toEqual({})
    expect(datosDePromoNueva(COMPLETA, GRUPOS)).toEqual({
      nombre: 'Finde',
      precio_efectivo: 25000,
      precio_transferencia: 26000,
      componentes: [
        { producto_id: 1, categoria: null, cantidad: 2 },
        { producto_id: null, categoria: 'empanada_comun', cantidad: 6 },
      ],
    })
  })

  it('solo en efectivo no pide ni manda el precio por transferencia', () => {
    const soloEfectivo = { ...COMPLETA, porTransferencia: false, precioTransferencia: '' }

    expect(controlarPromoNueva(soloEfectivo, GRUPOS)).toEqual({})
    expect(datosDePromoNueva(soloEfectivo, GRUPOS).precio_transferencia).toBeNull()
  })

  it('vacía, marca todo lo que falta', () => {
    expect(Object.keys(controlarPromoNueva(promoVacia(), GRUPOS)).sort()).toEqual([
      'lleva',
      'nombre',
      'precioEfectivo',
      'precioTransferencia',
    ])
  })

  it.each(['0', '1,5', '', '1001'])('la cantidad "%s" no vale', (cantidad) => {
    const mala = { ...COMPLETA, renglones: [renglon(1, 'producto-1', cantidad)] }

    expect(controlarPromoNueva(mala, GRUPOS).lleva).toContain('En cada renglón')
  })

  it('una sola cosa no es una promo', () => {
    const sola = { ...COMPLETA, renglones: [renglon(1, 'producto-1', '1')] }

    expect(controlarPromoNueva(sola, GRUPOS).lleva).toContain('al menos 2')
  })

  it('calcula cuánto sale suelto, según los gustos', () => {
    expect(precioSuelto(COMPLETA.renglones, GRUPOS, 'efectivo')).toEqual({
      minimo: 29200, // 2 x 8000 + 6 x 2200
      maximo: 30400, // 2 x 8000 + 6 x 2400
    })
    expect(precioSuelto(COMPLETA.renglones, GRUPOS, 'transferencia')?.minimo).toBe(33200)
    expect(precioSuelto(promoVacia().renglones, GRUPOS, 'efectivo')).toBeNull()
  })

  it('nunca conviene si no baja ni el precio más caro', () => {
    const suelto = { minimo: 29200, maximo: 30400 }

    expect(nuncaConviene('30400', suelto)).toBe(true)
    expect(nuncaConviene('30000', suelto)).toBe(false)
    expect(nuncaConviene('', suelto)).toBe(false)
    expect(nuncaConviene('99999', null)).toBe(false)
  })
})
