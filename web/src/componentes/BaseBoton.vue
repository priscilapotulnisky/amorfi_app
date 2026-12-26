<script setup lang="ts">
/**
 * El botón de la app. Variantes:
 * - principal: la acción más importante de la pantalla (rojo)
 * - secundario: otras acciones (borde)
 * - peligro: acciones que no se pueden deshacer fácil, como anular (rojo oscuro)
 */
withDefaults(
  defineProps<{
    variante?: 'principal' | 'secundario' | 'peligro'
    tipo?: 'button' | 'submit'
    cargando?: boolean
    deshabilitado?: boolean
    bloque?: boolean // ocupa todo el ancho
  }>(),
  { variante: 'principal', tipo: 'button', cargando: false, deshabilitado: false, bloque: false },
)
</script>

<template>
  <button
    :type="tipo"
    class="boton"
    :class="[`boton--${variante}`, { 'boton--bloque': bloque }]"
    :disabled="deshabilitado || cargando"
    :aria-busy="cargando"
  >
    <span v-if="cargando" class="boton__girador" aria-hidden="true"></span>
    <slot />
  </button>
</template>

<style scoped>
.boton {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--espacio-2);
  min-height: var(--alto-tocable);
  padding: 0 var(--espacio-5);
  border: 2px solid transparent;
  border-radius: var(--redondeo);
  font-weight: 600;
  cursor: pointer;
  transition:
    background-color var(--transicion),
    border-color var(--transicion),
    transform var(--transicion);
}

.boton:active:not(:disabled) {
  transform: scale(0.98);
}

.boton:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}

.boton--bloque {
  width: 100%;
}

.boton--principal {
  background: var(--rojo-fuerte);
  color: var(--texto-sobre-rojo);
}

.boton--principal:hover:not(:disabled) {
  background: var(--rojo-oscuro);
}

.boton--secundario {
  background: transparent;
  border-color: var(--crema-borde);
  color: var(--texto);
}

.boton--secundario:hover:not(:disabled) {
  border-color: var(--texto-suave);
}

.boton--peligro {
  background: var(--rojo-oscuro);
  color: var(--texto-sobre-rojo);
}

.boton__girador {
  width: 1em;
  height: 1em;
  border: 2px solid currentcolor;
  border-right-color: transparent;
  border-radius: 50%;
  animation: girar 700ms linear infinite;
}

@keyframes girar {
  to {
    transform: rotate(360deg);
  }
}
</style>
