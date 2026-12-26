<script setup lang="ts">
/** Una tarjeta: agrupa contenido sobre un fondo un poco más claro, con sombra suave. */
defineProps<{ titulo?: string }>()
</script>

<template>
  <section class="tarjeta">
    <h2 v-if="titulo" class="tarjeta__titulo">{{ titulo }}</h2>
    <slot />
  </section>
</template>

<style scoped>
.tarjeta {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-4);
  padding: var(--espacio-5);
  background: var(--crema-claro);
  border-radius: var(--redondeo-grande);
  box-shadow: var(--sombra);
}

.tarjeta__titulo {
  font-size: var(--tamano-grande);
}
</style>
