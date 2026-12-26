import { createRouter, createWebHistory, type RouterHistory } from 'vue-router'

import { useSesion } from '@/almacenes/sesion'
import PlantillaApp from '@/componentes/PlantillaApp.vue'

declare module 'vue-router' {
  interface RouteMeta {
    publica?: boolean // se puede ver sin haber entrado (el login)
    soloAdministrador?: boolean // el empleado no entra (va al inicio)
  }
}

/**
 * Crea el router con sus pantallas y su control de sesión.
 * La app usa uno solo (abajo); las pruebas crean uno nuevo cada vez, para no
 * arrastrar la pantalla en la que quedó la prueba anterior.
 */
export function crearRouter(historial: RouterHistory = createWebHistory(import.meta.env.BASE_URL)) {
  const router = createRouter({
    history: historial,
    routes: [
      {
        // Las pantallas con sesión van dentro de la plantilla (encabezado y menú).
        path: '/',
        component: PlantillaApp,
        children: [
          {
            path: '',
            name: 'inicio',
            // Se carga recién cuando se visita (así la app arranca más liviana).
            component: () => import('@/vistas/VistaInicio.vue'),
          },
          {
            path: 'vender',
            name: 'vender',
            component: () => import('@/vistas/VistaVender.vue'),
          },
          {
            path: 'stock',
            name: 'stock',
            component: () => import('@/vistas/VistaStock.vue'),
          },
          {
            path: 'caja',
            name: 'caja',
            component: () => import('@/vistas/VistaCaja.vue'),
          },
          {
            path: 'historial',
            name: 'historial',
            component: () => import('@/vistas/VistaHistorial.vue'),
          },
          {
            path: 'resumen',
            name: 'resumen',
            component: () => import('@/vistas/VistaResumen.vue'),
            meta: { soloAdministrador: true },
          },
          {
            path: 'usuarios',
            name: 'usuarios',
            component: () => import('@/vistas/VistaUsuarios.vue'),
            meta: { soloAdministrador: true },
          },
          {
            path: 'carta',
            name: 'carta',
            component: () => import('@/vistas/VistaCarta.vue'),
          },
        ],
      },
      {
        path: '/entrar',
        name: 'login',
        component: () => import('@/vistas/VistaLogin.vue'),
        meta: { publica: true },
      },
      // Cualquier otra dirección: al inicio.
      { path: '/:resto(.*)*', redirect: { name: 'inicio' } },
    ],
  })

  // Antes de cada pantalla: sin sesión, al login (y después se vuelve adonde iba).
  // Esto es comodidad: la seguridad de verdad la pone la API, que controla cada pedido.
  router.beforeEach(async (destino) => {
    const sesion = useSesion()
    if (!sesion.revisada) {
      try {
        await sesion.revisar()
      } catch {
        // La API no responde: se va al login, que muestra el error al intentar entrar.
      }
    }

    if (!destino.meta.publica && !sesion.entro) {
      return { name: 'login', query: destino.fullPath === '/' ? {} : { volver: destino.fullPath } }
    }
    if (destino.name === 'login' && sesion.entro) {
      return { name: 'inicio' }
    }
    if (destino.meta.soloAdministrador && !sesion.esAdministrador) {
      return { name: 'inicio' }
    }
  })

  return router
}

export default crearRouter()
