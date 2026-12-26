import { fileURLToPath, URL } from 'node:url'

import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import vueDevTools from 'vite-plugin-vue-devtools'

// Configuración de Vite: https://vite.dev/config/
export default defineConfig({
  plugins: [vue(), vueDevTools()],
  resolve: {
    alias: {
      // "@/..." apunta a src/ (ej.: import App from '@/App.vue').
      '@': fileURLToPath(new URL('./src', import.meta.url)),
    },
  },
  server: {
    // Mientras se desarrolla, todo lo que empiece con /api se le pasa a Flask.
    // Así el navegador ve un solo sitio (como en producción) y las cookies de
    // sesión y el código CSRF funcionan sin configuración extra.
    proxy: {
      '/api': 'http://127.0.0.1:5000',
    },
  },
})
