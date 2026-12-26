<script setup lang="ts">
/* La carta: provisoria, se arma en el próximo paso. */
import BaseTarjeta from '@/componentes/BaseTarjeta.vue'
</script>

<template>
  <div class="carta">
    <h1>Carta</h1>
    <BaseTarjeta>
      <p>Los productos y las promos llegan en el próximo paso.</p>
    </BaseTarjeta>
  </div>
</template>

<style scoped>
.carta {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-5);
}

.carta h1 {
  font-size: var(--tamano-titulo);
}
</style>
