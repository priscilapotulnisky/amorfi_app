import { afterEach, describe, expect, it, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'

import FormularioPreciosDeCategoria from '@/componentes/FormularioPreciosDeCategoria.vue'
import type { Producto } from '@/servicios/catalogo'

import { errorDeApi, llamada, respuesta, simularFetch } from './ayudantes'

function empanada(id: number, nombre: string, activo = true): Producto {
  return {
    id,
    nombre,
    descripcion: null,
    categoria: 'empanada_comun',
    precio_efectivo: 2200,
    precio_transferencia: 2200,
    activo,
  }
}

const EMPANADAS = [empanada(1, 'Carne'), empanada(2, 'Pollo'), empanada(3, 'Vieja', false)]

enableAutoUnmount(afterEach)

afterEach(() => {
  vi.unstubAllGlobals()
})

function montar() {
  return mount(FormularioPreciosDeCategoria, {
    props: { categoria: 'empanada_comun', nombre: 'Empanadas comunes', productos: EMPANADAS },
  })
}

function campos(vista: ReturnType<typeof mount>) {
  const [efectivo, transferencia] = vista.findAll('input')
  return { efectivo: efectivo!, transferencia: transferencia! }
}

async function enviar(vista: ReturnType<typeof mount>) {
  await vista.get('form').trigger('submit')
  await flushPromises()
}

describe('FormularioPreciosDeCategoria', () => {
  it('arranca con el precio actual y avisa cuántos productos activos cambian', () => {
    const vista = montar()
    const { efectivo, transferencia } = campos(vista)

    expect((efectivo.element as HTMLInputElement).value).toBe('2200')
    expect((transferencia.element as HTMLInputElement).value).toBe('2200')
    expect(vista.text()).toContain('Cambia el precio de 2 productos activos')
  })

  it('manda los precios nuevos a la API y avisa que se guardó', async () => {
    const fetch = simularFetch(
      respuesta(200, { categoria: 'empanada_comun', productos_actualizados: 2 }),
    )
    const vista = montar()
    const { efectivo, transferencia } = campos(vista)

    await efectivo.setValue('2.500')
    await transferencia.setValue('$ 2.600')
    await enviar(vista)

    const pedido = llamada(fetch, 0)
    expect([pedido.metodo, pedido.direccion]).toEqual(['PATCH', '/api/productos/precios'])
    expect(pedido.cuerpo).toEqual({
      categoria: 'empanada_comun',
      precio_efectivo: 2500,
      precio_transferencia: 2600,
    })
    expect(vista.emitted('guardado')).toEqual([[2500, 2600]])
  })

  it('un precio mal escrito no se manda', async () => {
    const fetch = simularFetch()
    const vista = montar()

    await campos(vista).efectivo.setValue('dos mil')
    await enviar(vista)

    expect(fetch).not.toHaveBeenCalled()
    expect(vista.text()).toContain('Un precio en pesos')
    expect(vista.emitted('guardado')).toBeUndefined()
  })

  it('si la API falla, muestra el error', async () => {
    simularFetch(errorDeApi(500, 'error_del_servidor', 'Algo salió mal en el servidor.'))
    const vista = montar()

    await enviar(vista)

    expect(vista.text()).toContain('Algo salió mal en el servidor.')
    expect(vista.emitted('guardado')).toBeUndefined()
  })
})
