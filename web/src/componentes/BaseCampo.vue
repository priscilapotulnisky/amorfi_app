<script setup lang="ts">
import { useId } from 'vue'

/** Un campo de formulario con su etiqueta y, si hace falta, su mensaje de error. */
withDefaults(
  defineProps<{
    etiqueta: string
    tipo?: 'text' | 'password' | 'number' | 'search' | 'date'
    error?: string
    autocompletar?: string // el "autocomplete" del navegador (ej.: "username")
    requerido?: boolean
    teclado?: 'text' | 'numeric' // en el celular, "numeric" abre el teclado de números
    largoMaximo?: number
  }>(),
  {
    tipo: 'text',
    error: undefined,
    autocompletar: 'off',
    requerido: false,
    teclado: 'text',
    largoMaximo: undefined,
  },
)

const valor = defineModel<string>({ default: '' })

// Ids únicos para unir la etiqueta y el error con el campo (lectores de pantalla).
const id = useId()
const idError = `${id}-error`
</script>

<template>
  <div class="campo">
    <label class="campo__etiqueta" :for="id">{{ etiqueta }}</label>
    <input
      :id="id"
      v-model="valor"
      class="campo__entrada"
      :class="{ 'campo__entrada--con-error': error }"
      :type="tipo"
      :autocomplete="autocompletar"
      :required="requerido"
      :inputmode="teclado"
      :maxlength="largoMaximo"
      :aria-invalid="error ? true : undefined"
      :aria-describedby="error ? idError : undefined"
    />
    <p v-if="error" :id="idError" class="campo__error">{{ error }}</p>
  </div>
</template>

<style scoped>
.campo {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-1);
}

.campo__etiqueta {
  font-size: var(--tamano-chico);
  font-weight: 600;
}

.campo__entrada {
  min-height: var(--alto-tocable);
  padding: 0 var(--espacio-4);
  background: var(--crema-claro);
  border: 2px solid var(--crema-borde);
  border-radius: var(--redondeo);
  transition: border-color var(--transicion);
}

.campo__entrada:hover {
  border-color: var(--texto-suave);
}

.campo__entrada:focus-visible {
  outline: none;
  border-color: var(--rojo-amorfi);
}

.campo__entrada--con-error {
  border-color: var(--rojo-fuerte);
}

.campo__error {
  color: var(--rojo-oscuro);
  font-size: var(--tamano-chico);
}
</style>
