import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia, type Pinia } from 'pinia'

import { useSesion } from '@/almacenes/sesion'
import VistaCarta from '@/vistas/VistaCarta.vue'

import { ANA, errorDeApi, respuesta, simularFetch } from './ayudantes'

const PRODUCTOS = [
  {
    id: 1,
    nombre: 'Muzzarella',
    descripcion: 'salsa, muzzarella',
    categoria: 'pizza',
    precio_efectivo: 8000,
    precio_transferencia: 8500,
    activo: true,
  },
  {
    id: 2,
    nombre: 'Carne',
    descripcion: null,
    categoria: 'empanada_comun',
    precio_efectivo: 2200,
    precio_transferencia: 2200,
    activo: true,
  },
  {
    id: 3,
    nombre: 'Vieja',
    descripcion: null,
    categoria: 'pizza',
    precio_efectivo: 1000,
    precio_transferencia: 1000,
    activo: false,
  },
]

const PROMOS = [
  {
    id: 9,
    nombre: 'Docena',
    descripcion: '12 x empanadas comunes (cualquier gusto)',
    precio_efectivo: 25000,
    precio_transferencia: null,
    activo: true,
    componentes: [],
  },
]

let pinia: Pinia

// Por defecto entra Ana, empleada. Las pruebas del administrador cambian el rol.
beforeEach(() => {
  pinia = createPinia()
  setActivePinia(pinia)
  useSesion().usuario = { ...ANA }
})

function montar() {
  return mount(VistaCarta, { global: { plugins: [pinia] } })
}

enableAutoUnmount(afterEach)

afterEach(() => {
  vi.unstubAllGlobals()
})

async function montarConLaCarta() {
  simularFetch(respuesta(200, PRODUCTOS), respuesta(200, PROMOS))
  const vista = montar()
  await flushPromises()
  return vista
}

describe('VistaCarta', () => {
  it('muestra los productos por categoría y las promos', async () => {
    const vista = await montarConLaCarta()

    const subtitulos = vista.findAll('h2').map((h) => h.text())
    expect(subtitulos).toEqual(['Pizzas', 'Empanadas comunes', 'Promos'])
    expect(vista.text()).toContain('salsa, muzzarella')
  })

  it('con dos precios distintos muestra los dos; si son iguales, uno', async () => {
    const vista = await montarConLaCarta()
    const [muzza, , carne] = vista.findAll('.item')

    expect(muzza!.text()).toContain('Efectivo')
    expect(muzza!.text()).toContain('Transf.')
    expect(carne!.text()).not.toContain('Efectivo')
  })

  it('la docena dice que es solo en efectivo', async () => {
    const vista = await montarConLaCarta()

    expect(vista.findAll('.item').at(-1)!.text()).toContain('Solo efectivo')
  })

  it('lo desactivado se marca', async () => {
    const vista = await montarConLaCarta()

    const desactivados = vista.findAll('.item--desactivado')
    expect(desactivados).toHaveLength(1)
    expect(desactivados[0]!.text()).toContain('Vieja')
    expect(desactivados[0]!.text()).toContain('Desactivado')
  })

  it('el buscador filtra mientras se escribe', async () => {
    const vista = await montarConLaCarta()

    await vista.get('input').setValue('carne')

    expect(vista.findAll('h2').map((h) => h.text())).toEqual(['Empanadas comunes'])
  })

  it('si no hay coincidencias, lo dice', async () => {
    const vista = await montarConLaCarta()

    await vista.get('input').setValue('sushi')

    expect(vista.text()).toContain('No hay nada que coincida con “sushi”.')
  })

  it('mientras carga, lo avisa', () => {
    vi.stubGlobal(
      'fetch',
      vi.fn<typeof fetch>(() => new Promise(() => {})),
    )
    const vista = montar()

    expect(vista.get('[role="status"]').text()).toBe('Cargando la carta…')
  })

  it('si falla, muestra el error y deja reintentar', async () => {
    simularFetch(
      errorDeApi(500, 'error_interno', 'Ocurrió un error inesperado.'),
      respuesta(200, PROMOS),
    )
    const vista = montar()
    await flushPromises()

    expect(vista.get('[role="alert"]').text()).toBe('Ocurrió un error inesperado.')

    simularFetch(respuesta(200, PRODUCTOS), respuesta(200, PROMOS))
    await vista.get('.carta__error button').trigger('click')
    await flushPromises()

    expect(vista.find('[role="alert"]').exists()).toBe(false)
    expect(vista.findAll('.item')).toHaveLength(4)
  })
})

describe('VistaCarta: lo del administrador', () => {
  it('el empleado no ve los botones para crear ni editar', async () => {
    const vista = await montarConLaCarta()

    expect(vista.text()).not.toContain('Nuevo producto')
    expect(vista.text()).not.toContain('Nueva promo')
    expect(vista.find('.item__editar').exists()).toBe(false)
  })

  it('el administrador crea un producto y aparece en la carta', async () => {
    useSesion().usuario = { ...ANA, rol: 'administrador' }
    const vista = await montarConLaCarta()

    await vista
      .findAll('button')
      .find((b) => b.text() === 'Nuevo producto')!
      .trigger('click')
    expect(vista.find('dialog').exists()).toBe(true)

    const nuevo = { ...PRODUCTOS[1], id: 4, nombre: 'Humita' }
    vista.findComponent({ name: 'FormularioProducto' }).vm.$emit('guardado', nuevo)
    await flushPromises()

    expect(vista.find('dialog').exists()).toBe(false)
    expect(vista.text()).toContain('Humita')
  })

  it('el administrador edita un producto y la carta se actualiza', async () => {
    useSesion().usuario = { ...ANA, rol: 'administrador' }
    const vista = await montarConLaCarta()

    await vista.get('[aria-label="Editar Carne"]').trigger('click')
    const formulario = vista.findComponent({ name: 'FormularioProducto' })
    expect(formulario.props('producto')).toMatchObject({ id: 2, nombre: 'Carne' })

    formulario.vm.$emit('guardado', {
      ...PRODUCTOS[1],
      precio_efectivo: 2400,
      precio_transferencia: 2400,
    })
    await flushPromises()

    expect(vista.text()).toContain('2.400')
    expect(vista.findAll('.item')).toHaveLength(4) // no se duplicó
  })
  it('el administrador cambia los precios de una categoría entera', async () => {
    useSesion().usuario = { ...ANA, rol: 'administrador' }
    const vista = await montarConLaCarta()

    // Solo las categorías donde todos valen lo mismo tienen el botón (las pizzas no).
    const botones = vista.findAll('button').filter((b) => b.text() === 'Cambiar precios')
    expect(botones).toHaveLength(1)
    await botones[0]!.trigger('click')

    const ventana = vista.findComponent({ name: 'FormularioPreciosDeCategoria' })
    expect(ventana.props('categoria')).toBe('empanada_comun')
    ventana.vm.$emit('guardado', 2500, 2600)
    await flushPromises()

    expect(vista.find('dialog').exists()).toBe(false)
    expect(vista.text()).toContain('2.500')
    expect(vista.text()).toContain('2.600')
  })

  it('el administrador crea una promo y aparece en la carta', async () => {
    useSesion().usuario = { ...ANA, rol: 'administrador' }
    const vista = await montarConLaCarta()

    await vista
      .findAll('button')
      .find((b) => b.text() === 'Nueva promo')!
      .trigger('click')
    const ventana = vista.findComponent({ name: 'FormularioPromoNueva' })
    expect(ventana.props('productos')).toHaveLength(3)

    ventana.vm.$emit('guardado', { ...PROMOS[0], id: 10, nombre: 'Promo del finde' })
    await flushPromises()

    expect(vista.find('dialog').exists()).toBe(false)
    expect(vista.text()).toContain('Promo del finde')
  })

  it('el administrador edita una promo y la carta se actualiza', async () => {
    useSesion().usuario = { ...ANA, rol: 'administrador' }
    const vista = await montarConLaCarta()

    await vista.get('[aria-label="Editar Docena"]').trigger('click')
    const ventana = vista.findComponent({ name: 'FormularioPromo' })
    expect(ventana.props('promo')).toMatchObject({ id: 9 })

    ventana.vm.$emit('guardado', { ...PROMOS[0], precio_efectivo: 27000 })
    await flushPromises()

    expect(vista.find('dialog').exists()).toBe(false)
    expect(vista.text()).toContain('27.000')
  })

  it('el empleado no ve el botón para cambiar precios', async () => {
    const vista = await montarConLaCarta()

    expect(vista.text()).not.toContain('Cambiar precios')
  })
})
