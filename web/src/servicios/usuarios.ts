/* Pedidos de los usuarios a la API (solo el administrador). */
import type { Rol, Usuario } from '@/almacenes/sesion'

import { api } from './api'

/** Lo que ve el administrador de cada usuario (nunca la contraseña). */
export interface UsuarioDetalle extends Usuario {
  activo: boolean
  creado_en: string
}

export interface DatosDeUsuarioNuevo {
  nombre_usuario: string
  nombre: string
  contrasena: string
  rol: Rol
}

/** Lo que se puede cambiar de un usuario (solo se manda lo que cambia). */
export interface CambiosDeUsuario {
  nombre?: string
  rol?: Rol
  activo?: boolean
}

/** Todos los usuarios, activos e inactivos. */
export function listarUsuarios(): Promise<UsuarioDetalle[]> {
  return api.obtener<UsuarioDetalle[]>('/usuarios')
}

export function crearUsuario(datos: DatosDeUsuarioNuevo): Promise<UsuarioDetalle> {
  return api.crear<UsuarioDetalle>('/usuarios', datos)
}

export function modificarUsuario(id: number, cambios: CambiosDeUsuario): Promise<UsuarioDetalle> {
  return api.modificar<UsuarioDetalle>(`/usuarios/${id}`, cambios)
}

/** Le pone una contraseña nueva (y la API cierra las sesiones que tenga abiertas). */
export async function cambiarContrasena(id: number, contrasena: string): Promise<void> {
  await api.reemplazar<void>(`/usuarios/${id}/contrasena`, { contrasena })
}
