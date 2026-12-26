# Amorfi — front

La app web de Amorfi: Vue 3 + TypeScript + Vite. Habla con la API (carpeta `api/`).

## Primeros pasos

Desde esta carpeta (`web/`):

1. Instalar las dependencias (las versiones exactas están en `package-lock.json`):

   ```sh
   npm install
   ```

2. Levantar la API en otra terminal (ver `api/README.md`), y después el front:

   ```sh
   npm run dev
   ```

   Vite le pasa a la API todo lo que empiece con `/api`.

## Comandos

| Comando              | Qué hace                                      |
| -------------------- | --------------------------------------------- |
| `npm run dev`        | Levanta el front para desarrollar             |
| `npm run test:unit`  | Corre las pruebas (Vitest)                    |
| `npm run lint`       | Revisa el código (oxlint + ESLint)            |
| `npm run format`     | Da formato al código (Prettier)               |
| `npm run type-check` | Revisa los tipos (vue-tsc)                    |
| `npm run build`      | Arma la versión para publicar (carpeta dist/) |

## Estructura

```
src/
  main.ts      → arranca la app (Pinia y el router)
  App.vue      → el componente principal
  router/      → las pantallas y sus direcciones
  pruebas/     → las pruebas
```
