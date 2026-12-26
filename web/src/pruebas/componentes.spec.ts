import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'

import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseCampo from '@/componentes/BaseCampo.vue'
import BaseTarjeta from '@/componentes/BaseTarjeta.vue'

describe('BaseBoton', () => {
  it('muestra su texto y avisa cuando lo tocan', async () => {
    const boton = mount(BaseBoton, { slots: { default: 'Vender' } })

    await boton.trigger('click')

    expect(boton.text()).toBe('Vender')
    expect(boton.emitted('click')).toHaveLength(1)
    expect(boton.attributes('type')).toBe('button') // no envía formularios sin querer
  })

  it('mientras carga no se puede tocar', () => {
    const boton = mount(BaseBoton, { props: { cargando: true } })

    expect(boton.attributes('disabled')).toBeDefined()
    expect(boton.attributes('aria-busy')).toBe('true')
  })

  it('usa la variante que se le pide', () => {
    const boton = mount(BaseBoton, { props: { variante: 'peligro' } })

    expect(boton.classes()).toContain('boton--peligro')
  })
})

describe('BaseCampo', () => {
  it('la etiqueta está unida al campo', () => {
    const campo = mount(BaseCampo, { props: { etiqueta: 'Usuario' } })

    const id = campo.get('input').attributes('id')
    expect(campo.get('label').attributes('for')).toBe(id)
    expect(campo.get('label').text()).toBe('Usuario')
  })

  it('avisa lo que se escribe (v-model)', async () => {
    const campo = mount(BaseCampo, { props: { etiqueta: 'Usuario', modelValue: '' } })

    await campo.get('input').setValue('ana')

    expect(campo.emitted('update:modelValue')?.[0]).toEqual(['ana'])
  })

  it('muestra el error y lo une al campo', () => {
    const campo = mount(BaseCampo, { props: { etiqueta: 'Clave', error: 'No es correcta.' } })

    const entrada = campo.get('input')
    const error = campo.get('.campo__error')
    expect(error.text()).toBe('No es correcta.')
    expect(entrada.attributes('aria-invalid')).toBe('true')
    expect(entrada.attributes('aria-describedby')).toBe(error.attributes('id'))
  })

  it('sin error no marca nada', () => {
    const campo = mount(BaseCampo, { props: { etiqueta: 'Usuario' } })

    expect(campo.find('.campo__error').exists()).toBe(false)
    expect(campo.get('input').attributes('aria-invalid')).toBeUndefined()
  })
})

describe('BaseTarjeta', () => {
  it('muestra su título y su contenido', () => {
    const tarjeta = mount(BaseTarjeta, {
      props: { titulo: 'Caja' },
      slots: { default: '<p>Total</p>' },
    })

    expect(tarjeta.get('h2').text()).toBe('Caja')
    expect(tarjeta.text()).toContain('Total')
  })
})

describe('BaseAviso', () => {
  it('un error se anuncia a los lectores de pantalla', () => {
    const aviso = mount(BaseAviso, { props: { tipo: 'error' }, slots: { default: 'Falló' } })

    expect(aviso.attributes('role')).toBe('alert')
    expect(aviso.classes()).toContain('aviso--error')
    expect(aviso.text()).toBe('Falló')
  })

  it('los demás avisos no interrumpen', () => {
    const aviso = mount(BaseAviso, { props: { tipo: 'exito' } })

    expect(aviso.attributes('role')).toBe('status')
  })
})
