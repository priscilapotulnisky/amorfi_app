<script setup lang="ts">
import { useId } from 'vue'

/** Una lista para elegir una opción, con su etiqueta y, si hace falta, su error. */
withDefaults(
  defineProps<{
    etiqueta: string
    opciones: { valor: string; texto: string }[]
    textoVacio?: string // la opción inicial, que no se puede elegir (ej.: "Elegí una")
    error?: string
    deshabilitado?: boolean
  }>(),
  { textoVacio: 'Elegí una', error: undefined, deshabilitado: false },
)

const valor = defineModel<string>({ default: '' })

const id = useId()
const idError = `${id}-error`
</script>

<template>
  <div class="selector">
    <label class="selector__etiqueta" :for="id">{{ etiqueta }}</label>
    <select
      :id="id"
      v-model="valor"
      class="selector__lista"
      :class="{ 'selector__lista--con-error': error }"
      :disabled="deshabilitado"
      :aria-invalid="error ? true : undefined"
      :aria-describedby="error ? idError : undefined"
    >
      <option value="" disabled>{{ textoVacio }}</option>
      <option v-for="opcion in opciones" :key="opcion.valor" :value="opcion.valor">
        {{ opcion.texto }}
      </option>
    </select>
    <p v-if="error" :id="idError" class="selector__error">{{ error }}</p>
  </div>
</template>

<style scoped>
.selector {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-1);
}

.selector__etiqueta {
  font-size: var(--tamano-chico);
  font-weight: 600;
}

.selector__lista {
  min-height: var(--alto-tocable);
  padding: 0 var(--espacio-4);
  background: var(--crema-claro);
  border: 2px solid var(--crema-borde);
  border-radius: var(--redondeo);
  transition: border-color var(--transicion);
}

.selector__lista:hover:not(:disabled) {
  border-color: var(--texto-suave);
}

.selector__lista:focus-visible {
  outline: none;
  border-color: var(--rojo-amorfi);
}

.selector__lista:disabled {
  opacity: 0.7;
}

.selector__lista--con-error {
  border-color: var(--rojo-fuerte);
}

.selector__error {
  color: var(--rojo-oscuro);
  font-size: var(--tamano-chico);
}
</style>
