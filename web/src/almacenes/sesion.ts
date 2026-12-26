/*
  Store de sesión (Pinia): quién entró y con qué rol, para toda la app.
  No guarda tokens: viajan en cookies httpOnly que el front no ve.
*/
import { computed, ref } from 'vue'
import { defineStore } from 'pinia'

import { api, cerrarSesionEnLaApi, ErrorDeApi } from '@/servicios/api'

export type Rol = 'administrador' | 'empleado'

export interface Usuario {
  id: number
  nombre_usuario: string
  nombre: string
  rol: Rol
}

export const useSesion = defineStore('sesion', () => {
  const usuario = ref<Usuario | null>(null)
  // Si ya se le preguntó a la API si hay una sesión abierta (al abrir la app).
  const revisada = ref(false)

  const entro = computed(() => usuario.value !== null)
  const esAdministrador = computed(() => usuario.value?.rol === 'administrador')

  /** Entra con usuario y contraseña. Si no son correctos, lanza un ErrorDeApi. */
  async function entrar(nombreUsuario: string, contrasena: string): Promise<void> {
    usuario.value = await api.crear<Usuario>('/sesion', {
      nombre_usuario: nombreUsuario,
      contrasena,
    })
    revisada.value = true
  }

  /** Pregunta a la API si ya hay una sesión abierta (ej.: al recargar la página). */
  async function revisar(): Promise<void> {
    try {
      usuario.value = await api.obtener<Usuario>('/sesion')
    } catch (error) {
      if (!(error instanceof ErrorDeApi) || error.estado !== 401) throw error
      usuario.value = null
    } finally {
      revisada.value = true
    }
  }

  /** Cierra la sesión en la API y la olvida acá. */
  async function salir(): Promise<void> {
    try {
      await cerrarSesionEnLaApi()
    } finally {
      // Aunque la API no responda, acá se olvida: la pantalla vuelve al login.
      olvidar()
    }
  }

  /** La olvida sin avisar a la API (ej.: la API dijo que la sesión ya no sirve). */
  function olvidar(): void {
    usuario.value = null
  }

  return { usuario, revisada, entro, esAdministrador, entrar, revisar, salir, olvidar }
})
