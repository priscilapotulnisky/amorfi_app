import { describe, expect, it } from 'vitest'
import { mount } from '@vue/test-utils'

import VistaLogin from '@/vistas/VistaLogin.vue'

describe('VistaLogin', () => {
  it('muestra el formulario', () => {
    const vista = mount(VistaLogin)

    expect(vista.get('h1').text()).toBe('Entrar')
    expect(vista.findAll('input')).toHaveLength(2)
    expect(vista.get('input[type="password"]').attributes('autocomplete')).toBe('current-password')
  })

  it('pide los dos campos', async () => {
    const vista = mount(VistaLogin)

    await vista.get('form').trigger('submit')

    expect(vista.text()).toContain('Escribí tu usuario.')
    expect(vista.text()).toContain('Escribí tu contraseña.')
  })

  it('un usuario de puros espacios no vale', async () => {
    const vista = mount(VistaLogin)
    const [usuario, contrasena] = vista.findAll('input')

    await usuario!.setValue('   ')
    await contrasena!.setValue('una contraseña')
    await vista.get('form').trigger('submit')

    expect(vista.text()).toContain('Escribí tu usuario.')
    expect(vista.text()).not.toContain('Escribí tu contraseña.')
  })

  it('con los dos campos, no marca errores', async () => {
    const vista = mount(VistaLogin)
    const [usuario, contrasena] = vista.findAll('input')

    await usuario!.setValue('ana')
    await contrasena!.setValue('una contraseña')
    await vista.get('form').trigger('submit')

    expect(vista.findAll('.campo__error')).toHaveLength(0)
  })
})
