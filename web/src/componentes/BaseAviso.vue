<script setup lang="ts">
/**
 * Un aviso en un recuadro: un error, algo que salió bien o una información.
 * Los de error se anuncian solos a los lectores de pantalla (role="alert").
 */
withDefaults(defineProps<{ tipo?: 'error' | 'exito' | 'info' }>(), { tipo: 'info' })
</script>

<template>
  <div class="aviso" :class="`aviso--${tipo}`" :role="tipo === 'error' ? 'alert' : 'status'">
    <slot />
  </div>
</template>

<style scoped>
.aviso {
  padding: var(--espacio-3) var(--espacio-4);
  border-left: 4px solid;
  border-radius: var(--redondeo);
  font-size: var(--tamano-chico);
}

.aviso--error {
  background: var(--rojo-suave);
  border-color: var(--rojo-fuerte);
  color: var(--rojo-oscuro);
}

.aviso--exito {
  background: var(--verde-suave);
  border-color: var(--verde);
  color: var(--verde);
}

.aviso--info {
  background: var(--ambar-suave);
  border-color: var(--ambar);
  color: var(--ambar);
}
</style>
