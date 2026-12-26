import { describe, expect, it } from 'vitest'

import type { Promo } from '@/servicios/catalogo'
import { cambiosDePromo, controlarPromo, formularioDePromo } from '@/utilidades/promos'

const PROMO: Promo = {
  id: 1,
  nombre: 'Promo 1',
  descripcion: '2 x Muzzarella',
  precio_efectivo: 15000,
  precio_transferencia: 16000,
  activo: true,
  componentes: [],
}

const DOCENA: Promo = { ...PROMO, id: 9, precio_efectivo: 25000, precio_transferencia: null }

describe('formularioDePromo', () => {
  it('arranca con los datos de la promo', () => {
    expect(formularioDePromo(PROMO)).toEqual({
      precioEfectivo: '15000',
      porTransferencia: true,
      precioTransferencia: '16000',
      activo: true,
    })
  })

  it('una promo solo en efectivo arranca sin transferencia', () => {
    const formulario = formularioDePromo(DOCENA)
    expect(formulario.porTransferencia).toBe(false)
    expect(formulario.precioTransferencia).toBe('')
  })
})

describe('controlarPromo', () => {
  it('sin errores si los precios están bien', () => {
    expect(controlarPromo(formularioDePromo(PROMO))).toEqual({})
  })

  it('marca los precios mal escritos', () => {
    const formulario = { ...formularioDePromo(PROMO), precioEfectivo: '', precioTransferencia: 'x' }
    expect(Object.keys(controlarPromo(formulario))).toEqual([
      'precioEfectivo',
      'precioTransferencia',
    ])
  })

  it('solo en efectivo, no controla el precio por transferencia', () => {
    expect(controlarPromo(formularioDePromo(DOCENA))).toEqual({})
  })
})

describe('cambiosDePromo', () => {
  it('sin cambios, no manda nada', () => {
    expect(cambiosDePromo(PROMO, formularioDePromo(PROMO))).toEqual({})
  })

  it('manda solo lo que cambió', () => {
    const formulario = { ...formularioDePromo(PROMO), precioEfectivo: '15.500', activo: false }
    expect(cambiosDePromo(PROMO, formulario)).toEqual({ precio_efectivo: 15500, activo: false })
  })

  it('pasar a solo efectivo manda la transferencia en null', () => {
    const formulario = { ...formularioDePromo(PROMO), porTransferencia: false }
    expect(cambiosDePromo(PROMO, formulario)).toEqual({ precio_transferencia: null })
  })

  it('una promo solo en efectivo puede pasar a valer por transferencia', () => {
    const formulario = {
      ...formularioDePromo(DOCENA),
      porTransferencia: true,
      precioTransferencia: '26000',
    }
    expect(cambiosDePromo(DOCENA, formulario)).toEqual({ precio_transferencia: 26000 })
  })
})
