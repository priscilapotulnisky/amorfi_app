import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { enableAutoUnmount, flushPromises, mount } from '@vue/test-utils'
import { createPinia, setActivePinia, type Pinia } from 'pinia'

import { useSesion } from '@/almacenes/sesion'
import VistaUsuarios from '@/vistas/VistaUsuarios.vue'

import { errorDeApi, llamada, respuesta, simularFetch } from './ayudantes'

const ADMIN = {
  id: 1,
  nombre_usuario: 'admin',
  nombre: 'Pri',
  rol: 'administrador',
  activo: true,
  creado_en: '2026-12-01T12:00:00Z',
}
const ANA = {
  id: 2,
  nombre_usuario: 'ana',
  nombre: 'Ana',
  rol: 'empleado',
  activo: true,
  creado_en: '2026-12-02T12:00:00Z',
}
const BETO = { ...ANA, id: 3, nombre_usuario: 'beto', nombre: 'Beto', activo: false }

let pinia: Pinia

beforeEach(() => {
  pinia = createPinia()
  setActivePinia(pinia)
  useSesion().usuario = {
    id: 1,
    nombre_usuario: 'admin',
    nombre: 'Pri',
    rol: 'administrador',
  }
})

enableAutoUnmount(afterEach)

afterEach(() => {
  vi.unstubAllGlobals()
})

async function montar() {
  const vista = mount(VistaUsuarios, { global: { plugins: [pinia] } })
  await flushPromises()
  return vista
}

type Vista = Awaited<ReturnType<typeof montar>>

function boton(vista: Vista, texto: string) {
  return vista.findAll('button').find((b) => b.text() === texto)!
}

async function enviar(vista: Vista) {
  await vista.get('dialog form').trigger('submit')
  await flushPromises()
}

describe('VistaUsuarios', () => {
  it('lista los usuarios con su rol; marca al propio y a los desactivados', async () => {
    simularFetch(respuesta(200, [ADMIN, ANA, BETO]))
    const vista = await montar()

    const filas = vista.findAll('.usuario').map((f) => f.text())
    expect(filas[0]).toContain('Vos')
    expect(filas[1]).toContain('ana · Empleado')
    expect(filas[2]).toContain('Desactivado')
  })

  it('crea un usuario y lo suma a la lista', async () => {
    const nuevo = { ...ANA, id: 4, nombre_usuario: 'caro', nombre: 'Caro' }
    const fetch = simularFetch(respuesta(200, [ADMIN]), respuesta(201, nuevo))
    const vista = await montar()

    await boton(vista, 'Nuevo usuario').trigger('click')
    const [nombre, usuario, contrasena] = vista.get('dialog').findAll('input:not([type=checkbox])')
    await nombre!.setValue('Caro')
    await usuario!.setValue('caro')
    await contrasena!.setValue('una-clave-larga')
    await enviar(vista)

    expect(llamada(fetch, 1).cuerpo).toEqual({
      nombre: 'Caro',
      nombre_usuario: 'caro',
      rol: 'empleado',
      contrasena: 'una-clave-larga',
    })
    expect(vista.find('dialog').exists()).toBe(false)
    expect(vista.text()).toContain('Se creó el usuario caro.')
    expect(vista.findAll('.usuario')).toHaveLength(2)
  })

  it('al crear, controla los datos antes de mandarlos', async () => {
    const fetch = simularFetch(respuesta(200, [ADMIN]))
    const vista = await montar()

    await boton(vista, 'Nuevo usuario').trigger('click')
    const [, usuario, contrasena] = vista.get('dialog').findAll('input:not([type=checkbox])')
    await usuario!.setValue('caro perez')
    await contrasena!.setValue('corta')
    await enviar(vista)

    expect(fetch).toHaveBeenCalledTimes(1)
    const texto = vista.get('dialog').text()
    expect(texto).toContain('Escribí el nombre.')
    expect(texto).toContain('sin espacios')
    expect(texto).toContain('Al menos 12 caracteres.')
  })

  it('"Mostrar la contraseña" la deja ver', async () => {
    simularFetch(respuesta(200, [ADMIN]))
    const vista = await montar()

    await boton(vista, 'Nuevo usuario').trigger('click')
    expect(vista.find('dialog input[type=password]').exists()).toBe(true)
    await vista.get('dialog input[type=checkbox]').setValue(true)

    expect(vista.find('dialog input[type=password]').exists()).toBe(false)
  })

  it('un usuario repetido se marca en su campo', async () => {
    simularFetch(
      respuesta(200, [ADMIN]),
      errorDeApi(409, 'nombre_usuario_en_uso', 'Ya existe un usuario con ese nombre.'),
    )
    const vista = await montar()

    await boton(vista, 'Nuevo usuario').trigger('click')
    const [nombre, usuario, contrasena] = vista.get('dialog').findAll('input:not([type=checkbox])')
    await nombre!.setValue('Otra Ana')
    await usuario!.setValue('ana')
    await contrasena!.setValue('una-clave-larga')
    await enviar(vista)

    expect(vista.get('dialog').text()).toContain('Ya existe un usuario con ese nombre.')
  })

  it('editar manda solo lo que cambió (desactivar)', async () => {
    const fetch = simularFetch(
      respuesta(200, [ADMIN, ANA]),
      respuesta(200, { ...ANA, activo: false }),
    )
    const vista = await montar()

    await vista.get('[aria-label="Editar Ana"]').trigger('click')
    await vista.get('dialog input[type=checkbox]').setValue(false)
    await enviar(vista)

    const pedido = llamada(fetch, 1)
    expect([pedido.metodo, pedido.direccion, pedido.cuerpo]).toEqual([
      'PATCH',
      '/api/usuarios/2',
      { activo: false },
    ])
    expect(vista.findAll('.usuario')[1]!.text()).toContain('Desactivado')
  })

  it('a uno mismo no se le puede cambiar el rol ni desactivar', async () => {
    simularFetch(respuesta(200, [ADMIN]))
    const vista = await montar()

    await vista.get('[aria-label="Editar Pri"]').trigger('click')

    const ventana = vista.get('dialog')
    expect(ventana.get('select').attributes('disabled')).toBeDefined()
    expect(ventana.get('input[type=checkbox]').attributes('disabled')).toBeDefined()
    expect(ventana.text()).toContain('Sos vos')
  })

  it('cambia la contraseña de un usuario', async () => {
    const fetch = simularFetch(respuesta(200, [ADMIN, ANA]), respuesta(204))
    const vista = await montar()

    await vista.get('[aria-label="Cambiar la contraseña de Ana"]').trigger('click')
    await vista.get('dialog input[type=password]').setValue('otra-clave-larga')
    await enviar(vista)

    const pedido = llamada(fetch, 1)
    expect([pedido.metodo, pedido.direccion, pedido.cuerpo]).toEqual([
      'PUT',
      '/api/usuarios/2/contrasena',
      { contrasena: 'otra-clave-larga' },
    ])
    expect(vista.find('dialog').exists()).toBe(false)
    expect(vista.text()).toContain('Se cambió la contraseña de Ana.')
  })

  it('una contraseña nueva corta no se manda', async () => {
    const fetch = simularFetch(respuesta(200, [ADMIN, ANA]))
    const vista = await montar()

    await vista.get('[aria-label="Cambiar la contraseña de Ana"]').trigger('click')
    await vista.get('dialog input[type=password]').setValue('corta')
    await enviar(vista)

    expect(fetch).toHaveBeenCalledTimes(1)
    expect(vista.get('dialog').text()).toContain('Al menos 12 caracteres.')
  })
})
