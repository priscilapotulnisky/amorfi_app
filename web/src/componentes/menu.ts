/*
  Las opciones del menú de la app. Para sumar una pantalla, se agrega una línea.
  "soloAdministrador": el empleado no la ve (igual, la API controla cada pedido).
*/
import type { NombreDeIcono } from './BaseIcono.vue'

export interface OpcionDelMenu {
  nombre: string // el nombre de la ruta
  texto: string
  icono: NombreDeIcono
  soloAdministrador?: boolean
}

export const OPCIONES_DEL_MENU: OpcionDelMenu[] = [
  { nombre: 'inicio', texto: 'Inicio', icono: 'inicio' },
  { nombre: 'vender', texto: 'Vender', icono: 'vender' },
  { nombre: 'stock', texto: 'Stock', icono: 'stock' },
  { nombre: 'caja', texto: 'Caja', icono: 'caja' },
  { nombre: 'historial', texto: 'Historial', icono: 'historial' },
  { nombre: 'carta', texto: 'Carta', icono: 'carta' },
  { nombre: 'resumen', texto: 'Resumen', icono: 'resumen', soloAdministrador: true },
  { nombre: 'usuarios', texto: 'Usuarios', icono: 'usuarios', soloAdministrador: true },
]

/** Las opciones que ve cada rol (de la lista indicada, o de la del menú). */
export function opcionesPara(
  esAdministrador: boolean,
  opciones: OpcionDelMenu[] = OPCIONES_DEL_MENU,
): OpcionDelMenu[] {
  return opciones.filter((opcion) => esAdministrador || !opcion.soloAdministrador)
}
