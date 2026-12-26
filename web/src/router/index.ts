import { createRouter, createWebHistory } from 'vue-router'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    // Por ahora la única pantalla es el login.
    { path: '/', redirect: { name: 'login' } },
    {
      path: '/entrar',
      name: 'login',
      // Se carga recién cuando se visita (así la app arranca más liviana).
      component: () => import('@/vistas/VistaLogin.vue'),
    },
  ],
})

export default router
