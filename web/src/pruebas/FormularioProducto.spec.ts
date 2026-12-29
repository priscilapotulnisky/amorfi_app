import { afterEach, describe, expect, it, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'

import FormularioProducto from '@/componentes/FormularioProducto.vue'
import type { Producto } from '@/servicios/catalogo'

import { errorDeApi, llamada, respuesta, simularFetch } from './ayudantes'

const MUZZA: Producto = {
  id: 1,
  nombre: 'Muzzarella',
  descripcion: 'salsa, muzzarella',
  categoria: 'pizza',
  precio_efectivo: 8000,
  precio_transferencia: 8500,
  activo: true,
}

const ATUN: Producto = {
  ...MUZZA,
  id: 2,
  nombre: 'Atún',
  descripcion: null,
  categoria: 'empanada_comun',
  precio_efectivo: 2200,
  precio_transferencia: 2200,
}

enableAutoUnmount(afterEach)

afterEach(() => {
  vi.unstubAllGlobals()
})

type Vista = ReturnType<typeof mount>

/** Los campos de texto en orden: nombre, descripción, efectivo, transferencia. */
function campos(vista: Vista) {
  const [nombre, descripcion, efectivo, transferencia] = vista.findAll('input:not([type=checkbox])')
  return {
    nombre: nombre!,
    descripcion: descripcion!,
    efectivo: efectivo!,
    transferencia: transferencia!,
  }
}

async function enviar(vista: Vista) {
  await vista.get('form').trigger('submit')
  await flushPromises()
}

describe('crear un producto', () => {
  it('manda los datos a la API y avisa que se guardó', async () => {
    const creado = { ...MUZZA, id: 50, nombre: 'Coca 1,5 L', categoria: 'otro' }
    const fetch = simularFetch(respuesta(201, creado))
    const vista = mount(FormularioProducto)
    const { nombre, efectivo, transferencia } = campos(vista)

    await nombre.setValue('Coca 1,5 L')
    await vista.get('select').setValue('otro')
    await efectivo.setValue('4.000')
    await transferencia.setValue('4000')
    await enviar(vista)

    const pedido = llamada(fetch, 0)
    expect([pedido.metodo, pedido.direccion]).toEqual(['POST', '/api/productos'])
    expect(pedido.cuerpo).toEqual({
      nombre: 'Coca 1,5 L',
      descripcion: null,
      categoria: 'otro',
      precio_efectivo: 4000,
      precio_transferencia: 4000,
    })
    expect(vista.emitted('guardado')?.[0]).toEqual([creado])
  })

  it('con datos que faltan, los marca y no llama a la API', async () => {
    const fetch = simularFetch()
    const vista = mount(FormularioProducto)

    await enviar(vista)

    expect(vista.text()).toContain('Escribí el nombre.')
    expect(vista.text()).toContain('Elegí la categoría.')
    expect(fetch).not.toHaveBeenCalled()
  })

  it('si el nombre ya existe, lo marca en el campo del nombre', async () => {
    simularFetch(
      errorDeApi(
        409,
        'producto_repetido',
        "Ya existe un producto llamado 'Coca' en esa categoría.",
      ),
    )
    const vista = mount(FormularioProducto)
    const { nombre, efectivo, transferencia } = campos(vista)
    await nombre.setValue('Coca')
    await vista.get('select').setValue('otro')
    await efectivo.setValue('4000')
    await transferencia.setValue('4000')

    await enviar(vista)

    expect(nombre.attributes('aria-invalid')).toBe('true')
    expect(vista.text()).toContain("Ya existe un producto llamado 'Coca'")
    expect(vista.emitted('guardado')).toBeUndefined()
  })
})

describe('editar un producto', () => {
  it('viene con sus datos, y a una pizza no se le cambia la categoría', () => {
    const vista = mount(FormularioProducto, { props: { producto: MUZZA } })

    expect((campos(vista).nombre.element as HTMLInputElement).value).toBe('Muzzarella')
    expect(vista.get('select').attributes('disabled')).toBeDefined()
    expect(vista.text()).toContain('La categoría de este producto no se puede cambiar.')
  })

  it('una empanada pasa de común a especial, con su precio nuevo', async () => {
    const guardado = { ...ATUN, categoria: 'empanada_especial', precio_efectivo: 2500 }
    const fetch = simularFetch(respuesta(200, guardado))
    const vista = mount(FormularioProducto, { props: { producto: ATUN } })
    const opciones = vista.findAll('select option:not([disabled])').map((o) => o.text())
    expect(opciones).toEqual(['Empanadas comunes', 'Empanadas especiales', 'Fatay', 'Postres'])
    expect(vista.text()).not.toContain('El precio no cambia solo')

    await vista.get('select').setValue('empanada_especial')
    expect(vista.text()).toContain('El precio no cambia solo')
    await campos(vista).efectivo.setValue('2500')
    await enviar(vista)

    expect(llamada(fetch, 0).cuerpo).toEqual({
      categoria: 'empanada_especial',
      precio_efectivo: 2500,
    })
    expect(vista.emitted('guardado')?.[0]).toEqual([guardado])
  })

  it('manda solo lo que cambió', async () => {
    const fetch = simularFetch(respuesta(200, { ...MUZZA, precio_efectivo: 8200, activo: false }))
    const vista = mount(FormularioProducto, { props: { producto: MUZZA } })

    await campos(vista).efectivo.setValue('8200')
    await vista.get('input[type=checkbox]').setValue(false)
    await enviar(vista)

    const pedido = llamada(fetch, 0)
    expect([pedido.metodo, pedido.direccion]).toEqual(['PATCH', '/api/productos/1'])
    expect(pedido.cuerpo).toEqual({ precio_efectivo: 8200, activo: false })
    expect(vista.emitted('guardado')).toHaveLength(1)
  })

  it('sin cambios, se cierra sin llamar a la API', async () => {
    const fetch = simularFetch()
    const vista = mount(FormularioProducto, { props: { producto: MUZZA } })

    await enviar(vista)

    expect(fetch).not.toHaveBeenCalled()
    expect(vista.emitted('cerrar')).toHaveLength(1)
  })

  it('cancelar cierra sin guardar', async () => {
    const vista = mount(FormularioProducto, { props: { producto: MUZZA } })

    await vista
      .findAll('button')
      .find((b) => b.text() === 'Cancelar')!
      .trigger('click')

    expect(vista.emitted('cerrar')).toHaveLength(1)
  })
})
