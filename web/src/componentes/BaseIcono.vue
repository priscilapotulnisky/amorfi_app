<script setup lang="ts">
/**
 * Íconos propios en SVG (sin librerías): líneas simples que toman el color del texto.
 * Para agregar uno, se suma su dibujo a la lista.
 */
const DIBUJOS = {
  inicio: 'M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z',
  carta: 'M4 4h11a3 3 0 0 1 3 3v13H7a3 3 0 0 1-3-3zM8 8h6M8 12h6M8 16h3',
  // Una bolsa de compras.
  vender: 'M5 8h14l-1 12a1 1 0 0 1-1 1H7a1 1 0 0 1-1-1zM9 8V6a3 3 0 0 1 6 0v2',
  // Una caja (de depósito).
  stock: 'M3 8l9-5 9 5v8l-9 5-9-5zM3 8l9 5 9-5M12 13v8',
  // Una billetera.
  caja: 'M4 6h14a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H4zM4 6V5a1 1 0 0 1 1-1h11M15 13h2',
  // Un reloj.
  historial: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v5l3 2',
  // Un gráfico de barras.
  resumen: 'M4 20h16M7 16v-5M12 16V6M17 16v-8',
  // Dos personas.
  usuarios:
    'M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8zM2 21a7 7 0 0 1 14 0M16 3.5a4 4 0 0 1 0 7M18 14a6 6 0 0 1 4 7',
  salir: 'M15 4h3a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-3M10 16l-4-4 4-4M6 12h10',
} as const

export type NombreDeIcono = keyof typeof DIBUJOS

defineProps<{ nombre: NombreDeIcono }>()
</script>

<template>
  <svg
    class="icono"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="2"
    stroke-linecap="round"
    stroke-linejoin="round"
    aria-hidden="true"
  >
    <path :d="DIBUJOS[nombre]" />
  </svg>
</template>

<style scoped>
.icono {
  width: 1.5rem;
  height: 1.5rem;
  flex-shrink: 0;
}
</style>
