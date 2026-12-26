import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { enableAutoUnmount, mount } from '@vue/test-utils'
import { createPinia, setActivePinia, type Pinia } from 'pinia'

import { usePedido } from '@/almacenes/pedido'
import VentanaItemLibre from '@/componentes/VentanaItemLibre.vue'
import VentanaMitiMiti from '@/componentes/VentanaMitiMiti.vue'
import VentanaPromo from '@/componentes/VentanaPromo.vue'
import type { Producto, Promo } from '@/servicios/catalogo'
import { promoParaElegir } from '@/utilidades/elegirPromo'
import { formatearPrecio } from '@/utilidades/formato'

function pizza(id: number, nombre: string): Producto {
  return {
    id,
    nombre,
    descripcion: null,
    categoria: 'pizza',
    precio_efectivo: 8000,
    precio_transferencia: 8500,
    activo: true,
  }
}

const PIZZAS = [pizza(1, 'Muzzarella'), pizza(2, 'Fugazzeta'), pizza(3, 'Especial')]

let pinia: Pinia

beforeEach(() => {
  pinia = createPinia()
  setActivePinia(pinia)
})

enableAutoUnmount(afterEach)

describe('VentanaMitiMiti', () => {
  function montar() {
    return mount(VentanaMitiMiti, { props: { pizzas: PIZZAS }, global: { plugins: [pinia] } })
  }

  it('ofrece las pizzas por nombre', () => {
    const vista = montar()
    const opciones = vista.findAll('select')[0]!.findAll('option:not([disabled])')

    expect(opciones.map((o) => o.text())).toEqual(['Especial', 'Fugazzeta', 'Muzzarella'])
  })

  it('suma el miti miti al pedido y se cierra', async () => {
    const vista = montar()
    const [primera, segunda] = vista.findAll('select')

    await primera!.setValue('1')
    await segunda!.setValue('3')
    await vista.get('input[value=molde]').setValue(true)
    await vista.get('form').trigger('submit')

    expect(usePedido().itemsParaLaApi).toEqual([
      { tipo: 'miti_miti', producto_id: 1, segundo_producto_id: 3, cantidad: 1, forma: 'molde' },
    ])
    expect(vista.emitted('cerrar')).toHaveLength(1)
  })

  it('pide elegir si es a la piedra o al molde', async () => {
    const vista = montar()
    const [primera, segunda] = vista.findAll('select')
    await primera!.setValue('1')
    await segunda!.setValue('3')

    await vista.get('form').trigger('submit')

    expect(vista.text()).toContain('Elegí si es a la piedra o al molde.')
    expect(usePedido().vacio).toBe(true)
    expect(vista.emitted('cerrar')).toBeUndefined()
  })

  it('pide las dos pizzas, y distintas', async () => {
    const vista = montar()
    const [primera, segunda] = vista.findAll('select')

    await vista.get('form').trigger('submit')
    expect(vista.findAll('.selector__error')).toHaveLength(2)

    await primera!.setValue('1')
    await segunda!.setValue('1')
    await vista.get('form').trigger('submit')

    expect(vista.text()).toContain('Elegí una pizza distinta')
    expect(usePedido().vacio).toBe(true)
    expect(vista.emitted('cerrar')).toBeUndefined()
  })
})

describe('VentanaItemLibre', () => {
  function montar() {
    return mount(VentanaItemLibre, { global: { plugins: [pinia] } })
  }

  it('suma el ítem al pedido y se cierra', async () => {
    const vista = montar()
    const [nombre, precio] = vista.findAll('input')

    await nombre!.setValue('  Baño ')
    await precio!.setValue('$ 1.500')
    await vista.get('form').trigger('submit')

    expect(usePedido().itemsParaLaApi).toEqual([
      { tipo: 'libre', nombre: 'Baño', precio: 1500, cantidad: 1 },
    ])
    expect(vista.emitted('cerrar')).toHaveLength(1)
  })

  it('pide el nombre y un precio válido', async () => {
    const vista = montar()

    await vista.findAll('input')[1]!.setValue('0')
    await vista.get('form').trigger('submit')

    expect(vista.text()).toContain('Escribí qué es.')
    expect(vista.text()).toContain('Un precio en pesos')
    expect(usePedido().vacio).toBe(true)
  })
})

describe('VentanaPromo', () => {
  const MUZZA = PIZZAS[0]!
  const ESPECIAL = PIZZAS[2]!
  const POLLO: Producto = { ...MUZZA, id: 4, nombre: 'Pollo', categoria: 'empanada_comun' }
  const CARNE: Producto = { ...POLLO, id: 5, nombre: 'Carne' }

  function promo(componentes: Promo['componentes'], cambios: Partial<Promo> = {}): Promo {
    return {
      id: 8,
      nombre: 'Promo 8',
      descripcion: '',
      precio_efectivo: 40000,
      precio_transferencia: 42000,
      activo: true,
      componentes,
      ...cambios,
    }
  }

  // Como la promo 8, más chica: 2 Muzzarella, 1 Especial y 3 empanadas comunes.
  const PROMO = promo([
    { producto_id: 1, categoria: null, cantidad: 2 },
    { producto_id: 3, categoria: null, cantidad: 1 },
    { producto_id: null, categoria: 'empanada_comun', cantidad: 3 },
  ])

  function montar(p: Promo = PROMO) {
    const armada = promoParaElegir(p, [MUZZA, ESPECIAL, POLLO, CARNE])!
    return mount(VentanaPromo, { props: { armada }, global: { plugins: [pinia] } })
  }

  type Vista = ReturnType<typeof montar>

  const boton = (vista: Vista, texto: string) =>
    vista.findAll('button').find((b) => b.text() === texto || b.attributes('aria-label') === texto)!

  /** Elige la forma de cada pizza, en orden (las filas están en el orden de la promo). */
  async function elegirFormas(vista: Vista, formas: string[]) {
    const grupos = vista.findAll('[role=radiogroup]')
    for (const [i, forma] of formas.entries()) {
      await grupos[i]!.get(`input[value=${forma}]`).setValue(true)
    }
  }

  it('muestra el precio con el medio elegido y una fila por pizza', () => {
    usePedido().medio = 'credito'
    const vista = montar()

    expect(vista.get('.promo__precio').text()).toContain(formatearPrecio(46200))
    expect(vista.findAll('.pizza__nombre').map((n) => n.text())).toEqual([
      'Muzzarella 1',
      'Muzzarella 2',
      'Especial',
    ])
  })

  it('no deja agregar hasta elegir todo, y dice qué falta', async () => {
    const vista = montar()
    expect(vista.text()).toContain('Falta elegir: la forma de 3 pizzas y 3 empanadas.')
    expect(vista.text()).toContain('Faltan 3 de 3')

    await elegirFormas(vista, ['piedra', 'molde'])
    await boton(vista, 'Sumar Pollo').trigger('click')

    expect(vista.text()).toContain('Falta elegir: la forma de 1 pizza y 2 empanadas.')
    expect(boton(vista, 'Agregar al pedido').attributes('disabled')).toBeDefined()
  })

  it('no deja elegir más empanadas de las que lleva', async () => {
    const vista = montar()

    for (let i = 0; i < 3; i++) await boton(vista, 'Sumar Carne').trigger('click')

    expect(vista.text()).toContain('Listas las 3')
    expect(boton(vista, 'Sumar Pollo').attributes('disabled')).toBeDefined()
    await boton(vista, 'Restar Carne').trigger('click')
    expect(vista.text()).toContain('Faltan 1 de 3')
  })

  it('los atajos eligen la forma de todas; al agregar, suma cada cosa y se cierra', async () => {
    const vista = montar()

    await boton(vista, 'Todas al molde').trigger('click')
    await elegirFormas(vista, ['molde', 'piedra'])
    await boton(vista, 'Sumar Pollo').trigger('click')
    await boton(vista, 'Sumar Carne').trigger('click')
    await boton(vista, 'Sumar Carne').trigger('click')
    await vista.get('form').trigger('submit')

    expect(usePedido().itemsParaLaApi).toEqual([
      { tipo: 'producto', producto_id: 1, cantidad: 1, forma: 'molde' },
      { tipo: 'producto', producto_id: 1, cantidad: 1, forma: 'piedra' },
      { tipo: 'producto', producto_id: 3, cantidad: 1, forma: 'molde' },
      { tipo: 'producto', producto_id: 5, cantidad: 2 },
      { tipo: 'producto', producto_id: 4, cantidad: 1 },
    ])
    expect(vista.emitted('cerrar')).toHaveLength(1)
  })

  it('una promo solo en efectivo avisa que con otro medio se cobra suelto', () => {
    usePedido().medio = 'transferencia'
    const vista = montar(promo(PROMO.componentes, { precio_transferencia: null }))

    expect(vista.text()).toContain('Con precios de transferencia no vale: se cobra suelto.')
  })
})
