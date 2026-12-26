/* Reglas de los formularios de usuarios (puras: sin API ni pantalla, se prueban solas). */
import type { Rol } from '@/almacenes/sesion'
import type { CambiosDeUsuario, UsuarioDetalle } from '@/servicios/usuarios'

// Los mismos topes que controla la API.
export const LARGO_MINIMO_CONTRASENA = 12
export const LARGO_MAXIMO_CONTRASENA = 128
export const LARGO_MAXIMO_NOMBRE_USUARIO = 50
export const LARGO_MAXIMO_NOMBRE = 100

export const ROLES: { valor: Rol; texto: string }[] = [
  { valor: 'empleado', texto: 'Empleado' },
  { valor: 'administrador', texto: 'Administrador' },
]

/** El error de un nombre de usuario (para entrar), o undefined si está bien. */
export function errorDeNombreDeUsuario(nombreUsuario: string): string | undefined {
  const limpio = nombreUsuario.trim()
  if (!limpio) return 'Escribí con qué nombre va a entrar.'
  if (limpio.length > LARGO_MAXIMO_NOMBRE_USUARIO)
    return `Hasta ${LARGO_MAXIMO_NOMBRE_USUARIO} caracteres.`
  if (!/^[A-Za-z0-9._-]+$/.test(limpio))
    return 'Solo letras sin acentos, números, punto, guion y guion bajo (sin espacios).'
  return undefined
}

/** El error de un nombre para mostrar, o undefined si está bien. */
export function errorDeNombre(nombre: string): string | undefined {
  const limpio = nombre.trim()
  if (!limpio) return 'Escribí el nombre.'
  if (limpio.length > LARGO_MAXIMO_NOMBRE) return `Hasta ${LARGO_MAXIMO_NOMBRE} caracteres.`
  return undefined
}

/** El error de una contraseña, o undefined si está bien. */
export function errorDeContrasena(contrasena: string): string | undefined {
  if (contrasena.length < LARGO_MINIMO_CONTRASENA)
    return `Al menos ${LARGO_MINIMO_CONTRASENA} caracteres.`
  if (contrasena.length > LARGO_MAXIMO_CONTRASENA)
    return `Hasta ${LARGO_MAXIMO_CONTRASENA} caracteres.`
  return undefined
}

/** Solo lo que cambió respecto del usuario. */
export function cambiosDeUsuario(
  usuario: UsuarioDetalle,
  formulario: { nombre: string; rol: Rol; activo: boolean },
): CambiosDeUsuario {
  const cambios: CambiosDeUsuario = {}
  const nombre = formulario.nombre.trim()
  if (nombre !== usuario.nombre) cambios.nombre = nombre
  if (formulario.rol !== usuario.rol) cambios.rol = formulario.rol
  if (formulario.activo !== usuario.activo) cambios.activo = formulario.activo
  return cambios
}
