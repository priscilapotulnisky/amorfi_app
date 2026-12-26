import { resolve } from 'node:path'

import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import vueDevTools from 'vite-plugin-vue-devtools'

// Configuración de Vite: https://vite.dev/config/
export default defineConfig({
  plugins: [vue(), vueDevTools()],
  resolve: {
    alias: {
      // "@/..." apunta a src/ (ej.: import App from '@/App.vue').
      // Se arma desde la carpeta en la que se corre (npm siempre corre en web/), y no
      // desde la ubicación de este archivo: en Windows esa ruta puede decir "C:\" cuando
      // la terminal dice "c:\", y entonces Vue se carga dos veces y las pruebas fallan.
      '@': resolve(process.cwd(), 'src'),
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
