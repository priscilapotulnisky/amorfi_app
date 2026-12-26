import { mergeConfig, defineConfig, configDefaults } from 'vitest/config'
import viteConfig from './vite.config.ts'

// Configuración de las pruebas: la de Vite, más un navegador simulado (jsdom).
// Sin "root": en Windows, si la terminal abre la carpeta como "c:\" y la ruta calculada
// dice "C:\", Vitest se confunde. Así usa siempre la carpeta desde la que se corre.
export default mergeConfig(
  viteConfig,
  defineConfig({
    test: {
      environment: 'jsdom',
      exclude: [...configDefaults.exclude, 'e2e/**'],
    },
  }),
)
