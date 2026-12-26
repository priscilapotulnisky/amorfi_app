import { afterEach, beforeEach, describe, expect, it } from 'vitest'
import { enableAutoUnmount, mount } from '@vue/test-utils'
import { createPinia, setActivePinia, type Pinia } from 'pinia'

import { usePedido } from '@/almacenes/pedido'
import VentanaItemLibre from '@/componentes/VentanaItemLibre.vue'
import VentanaMitiMiti from '@/componentes/VentanaMitiMiti.vue'
import type { Producto } from '@/servicios/catalogo'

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
