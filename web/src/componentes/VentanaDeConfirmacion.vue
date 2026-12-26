<script setup lang="ts">
/**
 * Pide confirmación antes de algo que no se deshace (anular, cerrar la caja...).
 * Hace la acción ella misma: mientras tanto muestra que está trabajando y, si falla,
 * muestra el error sin cerrarse.
 */
import { ref } from 'vue'

import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseVentana from '@/componentes/BaseVentana.vue'
import { ErrorDeApi } from '@/servicios/api'

const props = defineProps<{
  titulo: string
  textoDelBoton: string
  accion: () => Promise<void>
}>()
const emit = defineEmits<{ hecho: []; cerrar: [] }>()

const trabajando = ref(false)
const error = ref('')

async function confirmar() {
  error.value = ''
  trabajando.value = true
  try {
    await props.accion()
    emit('hecho')
  } catch (e) {
    error.value = e instanceof ErrorDeApi ? e.message : 'Algo salió mal. Probá de nuevo.'
  } finally {
    trabajando.value = false
  }
}
</script>

<template>
  <BaseVentana :titulo="titulo" @cerrar="emit('cerrar')">
    <div class="confirmacion">
      <slot />
      <BaseAviso v-if="error" tipo="error">{{ error }}</BaseAviso>
      <div class="confirmacion__acciones">
        <BaseBoton variante="secundario" @click="emit('cerrar')">Volver</BaseBoton>
        <BaseBoton variante="peligro" :cargando="trabajando" @click="confirmar">
          {{ textoDelBoton }}
        </BaseBoton>
      </div>
    </div>
  </BaseVentana>
</template>

<style scoped>
.confirmacion {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-4);
}

.confirmacion__acciones {
  display: flex;
  justify-content: flex-end;
  gap: var(--espacio-3);
}
</style>
