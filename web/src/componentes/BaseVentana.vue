<script setup lang="ts">
/**
 * Una ventana encima de la pantalla (usa <dialog> del navegador: el foco queda adentro
 * y la tecla Esc la cierra). En el celular ocupa el ancho y sale desde abajo.
 */
import { onMounted, ref } from 'vue'

defineProps<{ titulo: string }>()
const emit = defineEmits<{ cerrar: [] }>()

const ventana = ref<HTMLDialogElement>()

onMounted(() => {
  const dialogo = ventana.value
  if (!dialogo) return
  // Algunos entornos (como el de las pruebas) no tienen showModal.
  if (typeof dialogo.showModal === 'function') dialogo.showModal()
  else dialogo.setAttribute('open', '')
})
</script>

<template>
  <dialog
    ref="ventana"
    class="ventana"
    aria-labelledby="titulo-de-la-ventana"
    @cancel.prevent="emit('cerrar')"
  >
    <header class="ventana__encabezado">
      <h2 id="titulo-de-la-ventana" class="ventana__titulo">{{ titulo }}</h2>
      <button type="button" class="ventana__cerrar" aria-label="Cerrar" @click="emit('cerrar')">
        ✕
      </button>
    </header>
    <slot />
  </dialog>
</template>

<style scoped>
.ventana {
  width: min(32rem, 100% - 2rem);
  max-height: calc(100dvh - 2rem);
  padding: var(--espacio-5);
  overflow-y: auto;
  background: var(--crema-claro);
  border: none;
  border-radius: var(--redondeo-grande);
  box-shadow: var(--sombra);
  color: var(--texto);
}

.ventana::backdrop {
  background: rgb(42 31 26 / 45%);
}

.ventana__encabezado {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--espacio-4);
  margin-bottom: var(--espacio-4);
}

.ventana__titulo {
  font-size: var(--tamano-grande);
}

.ventana__cerrar {
  width: 2.75rem;
  height: 2.75rem;
  background: none;
  border: none;
  border-radius: var(--redondeo);
  color: var(--texto-suave);
  font-size: 1.25rem;
  cursor: pointer;
}

.ventana__cerrar:hover {
  background: var(--crema-borde);
}

/* Celular: ocupa el ancho y queda pegada abajo, a mano del pulgar. */
@media (width < 48rem) {
  .ventana {
    width: 100%;
    max-width: none;
    margin: auto 0 0;
    border-radius: var(--redondeo-grande) var(--redondeo-grande) 0 0;
    padding-bottom: calc(var(--espacio-5) + env(safe-area-inset-bottom));
  }
}
</style>
