import './estilos/base.css'

import { createApp } from 'vue'
import { createPinia } from 'pinia'

import App from './App.vue'
import router from './router'
import { useSesion } from './almacenes/sesion'
import { configurarAlPerderLaSesion } from './servicios/api'

const app = createApp(App)

app.use(createPinia())
app.use(router)

// Si la API dice que la sesión ya no sirve (venció o se cerró), se vuelve al login.
configurarAlPerderLaSesion(() => {
  useSesion().olvidar()
  const actual = router.currentRoute.value
  if (!actual.meta.publica) {
    void router.push({ name: 'login', query: { volver: actual.fullPath } })
  }
})

app.mount('#app')
