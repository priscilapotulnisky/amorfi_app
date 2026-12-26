import { describe, expect, it } from 'vitest'

import type { UsuarioDetalle } from '@/servicios/usuarios'
import {
  cambiosDeUsuario,
  errorDeContrasena,
  errorDeNombre,
  errorDeNombreDeUsuario,
} from '@/utilidades/usuarios'

describe('reglas de los usuarios', () => {
  it('el usuario para entrar: sin espacios ni acentos', () => {
    expect(errorDeNombreDeUsuario('ana.perez_2')).toBeUndefined()
    expect(errorDeNombreDeUsuario('')).toBeDefined()
    expect(errorDeNombreDeUsuario('ana perez')).toContain('sin espacios')
    expect(errorDeNombreDeUsuario('ñoqui')).toBeDefined()
  })

  it('el nombre no puede quedar vacío', () => {
    expect(errorDeNombre('  ')).toBe('Escribí el nombre.')
    expect(errorDeNombre('Ana')).toBeUndefined()
  })

  it('la contraseña: de 12 a 128 caracteres', () => {
    expect(errorDeContrasena('corta')).toBe('Al menos 12 caracteres.')
    expect(errorDeContrasena('x'.repeat(12))).toBeUndefined()
    expect(errorDeContrasena('x'.repeat(129))).toBe('Hasta 128 caracteres.')
  })

  it('solo manda lo que cambió', () => {
    const ana: UsuarioDetalle = {
      id: 1,
      nombre_usuario: 'ana',
      nombre: 'Ana',
      rol: 'empleado',
      activo: true,
      creado_en: '2026-12-01T12:00:00Z',
    }

    expect(cambiosDeUsuario(ana, { nombre: ' Ana ', rol: 'empleado', activo: true })).toEqual({})
    expect(
      cambiosDeUsuario(ana, { nombre: 'Ana P.', rol: 'administrador', activo: false }),
    ).toEqual({ nombre: 'Ana P.', rol: 'administrador', activo: false })
  })
})
