import { afterEach, describe, expect, it, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'

import FormularioPromoNueva from '@/componentes/FormularioPromoNueva.vue'
import type { Producto } from '@/servicios/catalogo'

import { errorDeApi, llamada, respuesta, simularFetch } from './ayudantes'

const MUZZA: Producto = {
  id: 1,
  nombre: 'Muzzarella',
  descripcion: null,
  categoria: 'pizza',
  precio_efectivo: 8000,
  precio_transferencia: 8500,
  activo: true,
}
const ESPECIAL: Producto = { ...MUZZA, id: 2, nombre: 'Especial', precio_efectivo: 9000 }

enableAutoUnmount(afterEach)

afterEach(() => {
  vi.unstubAllGlobals()
})

function montar() {
  return mount(FormularioPromoNueva, { props: { productos: [MUZZA, ESPECIAL] } })
}

type Vista = ReturnType<typeof montar>

async function apretar(vista: Vista, texto: string) {
  await vista
    .findAll('button')
    .find((b) => b.text() === texto)!
    .trigger('click')
}

async function enviar(vista: Vista) {
  await vista.get('form').trigger('submit')
  await flushPromises()
}

/** Completa 2 Muzzarella + 1 Especial con esos precios. */
async function completar(vista: Vista, efectivo: string, transferencia: string) {
  await apretar(vista, 'Agregar otro')
  await vista.get('[aria-label="Cantidad del renglón 1"]').setValue('2')
  await vista.get('[aria-label="Qué lleva el renglón 1"]').setValue('producto-1')
  await vista.get('[aria-label="Qué lleva el renglón 2"]').setValue('producto-2')
  const campos = vista.findAll('.campo__entrada')
  await campos[0]!.setValue('Finde')
  await campos[1]!.setValue(efectivo)
  await campos[2]!.setValue(transferencia)
}

describe('FormularioPromoNueva', () => {
  it('crea la promo con los productos elegidos', async () => {
    const creada = { id: 10, nombre: 'Finde' }
    const fetch = simularFetch(respuesta(201, creada))
    const vista = montar()

    await completar(vista, '22000', '23000')
    expect(vista.text()).toContain('25.000') // suelto: 2 x 8000 + 9000
    expect(vista.text()).not.toContain('no se va a aplicar')
    await enviar(vista)

    const pedido = llamada(fetch, 0)
    expect([pedido.metodo, pedido.direccion]).toEqual(['POST', '/api/promos'])
    expect(pedido.cuerpo).toEqual({
      nombre: 'Finde',
      precio_efectivo: 22000,
      precio_transferencia: 23000,
      componentes: [
        { producto_id: 1, categoria: null, cantidad: 2 },
        { producto_id: 2, categoria: null, cantidad: 1 },
      ],
    })
    expect(vista.emitted('guardado')).toEqual([[creada]])
  })

  it('avisa si suelto sale igual o menos', async () => {
    const vista = montar()

    await completar(vista, '25000', '23000')

    expect(vista.text()).toContain('no se va a aplicar en efectivo:')
  })

  it('se puede sacar un renglón, pero siempre queda uno', async () => {
    const vista = montar()
    expect(vista.find('[aria-label="Sacar el renglón 1"]').exists()).toBe(false)

    await apretar(vista, 'Agregar otro')
    await vista.get('[aria-label="Sacar el renglón 1"]').trigger('click')

    expect(vista.findAll('select')).toHaveLength(1)
  })

  it('con datos que faltan, no llama a la API', async () => {
    const fetch = simularFetch()
    const vista = montar()

    await enviar(vista)

    expect(vista.text()).toContain('Escribí el nombre.')
    expect(vista.text()).toContain('En cada renglón')
    expect(fetch).not.toHaveBeenCalled()
  })

  it('si el nombre ya existe, lo marca en el campo del nombre', async () => {
    simularFetch(errorDeApi(409, 'promo_repetida', "Ya existe una promo llamada 'Finde'."))
    const vista = montar()

    await completar(vista, '22000', '23000')
    await enviar(vista)

    expect(vista.findAll('.campo__entrada')[0]!.attributes('aria-invalid')).toBe('true')
    expect(vista.text()).toContain("Ya existe una promo llamada 'Finde'.")
    expect(vista.emitted('guardado')).toBeUndefined()
  })
})
