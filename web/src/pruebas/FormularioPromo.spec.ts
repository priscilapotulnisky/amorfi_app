import { afterEach, describe, expect, it, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'

import FormularioPromo from '@/componentes/FormularioPromo.vue'
import type { Promo } from '@/servicios/catalogo'

import { errorDeApi, llamada, respuesta, simularFetch } from './ayudantes'

const PROMO: Promo = {
  id: 1,
  nombre: 'Promo 1',
  descripcion: '2 x Muzzarella',
  precio_efectivo: 15000,
  precio_transferencia: 16000,
  activo: true,
  componentes: [],
}

enableAutoUnmount(afterEach)

afterEach(() => {
  vi.unstubAllGlobals()
})

function montar() {
  return mount(FormularioPromo, { props: { promo: PROMO } })
}

async function enviar(vista: ReturnType<typeof mount>) {
  await vista.get('form').trigger('submit')
  await flushPromises()
}

describe('FormularioPromo', () => {
  it('pasar a solo efectivo esconde el precio por transferencia y lo manda en null', async () => {
    const guardada = { ...PROMO, precio_transferencia: null }
    const fetch = simularFetch(respuesta(200, guardada))
    const vista = montar()
    const [porTransferencia] = vista.findAll('input[type=checkbox]')

    expect(vista.text()).toContain('Precio por transferencia')
    await porTransferencia!.setValue(false)
    expect(vista.text()).not.toContain('Precio por transferencia')
    await enviar(vista)

    const pedido = llamada(fetch, 0)
    expect([pedido.metodo, pedido.direccion]).toEqual(['PATCH', '/api/promos/1'])
    expect(pedido.cuerpo).toEqual({ precio_transferencia: null })
    expect(vista.emitted('guardado')).toEqual([[guardada]])
  })

  it('sin cambios, cierra sin llamar a la API', async () => {
    const fetch = simularFetch()
    const vista = montar()

    await enviar(vista)

    expect(fetch).not.toHaveBeenCalled()
    expect(vista.emitted('cerrar')).toHaveLength(1)
  })

  it('un precio mal escrito no se manda', async () => {
    const fetch = simularFetch()
    const vista = montar()

    await vista.findAll('input:not([type=checkbox])')[0]!.setValue('quince mil')
    await enviar(vista)

    expect(fetch).not.toHaveBeenCalled()
    expect(vista.text()).toContain('Un precio en pesos')
  })

  it('si la API falla, muestra el error', async () => {
    simularFetch(errorDeApi(404, 'promo_no_encontrada', 'La promo no existe.'))
    const vista = montar()

    await vista.findAll('input[type=checkbox]')[1]!.setValue(false)
    await enviar(vista)

    expect(vista.text()).toContain('La promo no existe.')
    expect(vista.emitted('guardado')).toBeUndefined()
  })
})
