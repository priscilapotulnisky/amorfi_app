<script setup lang="ts">
/**
 * Las salidas de stock de hoy (regalos, consumo del personal), de la más nueva a la más
 * vieja: hora, motivo, quién la cargó, qué salió y la nota.
 * Las anuladas quedan a la vista, tachadas. Cada vigente tiene su botón "Anular" (avisa
 * con el evento; la confirmación la pide quien la usa).
 */
import { computed } from 'vue'

import type { Salida } from '@/servicios/stock'
import { formatearHora } from '@/utilidades/formato'
import { describirItems, TEXTO_DEL_MOTIVO } from '@/utilidades/stock'

const props = defineProps<{ salidas: Salida[] }>()
const emit = defineEmits<{ anular: [salida: Salida] }>()

const ordenadas = computed(() => [...props.salidas].reverse())
</script>

<template>
  <p v-if="!salidas.length" class="sin-salidas">Hoy no hubo salidas.</p>
  <ul v-else class="salidas">
    <li
      v-for="salida in ordenadas"
      :key="salida.id"
      class="salida"
      :class="{ 'salida--anulada': salida.anulado }"
    >
      <span class="salida__hora">{{ formatearHora(salida.creado_en) }}</span>
      <span class="salida__texto">
        <span class="salida__items">{{ describirItems(salida.items) }}</span>
        <span class="salida__datos">
          {{ TEXTO_DEL_MOTIVO[salida.motivo] }} · {{ salida.usuario
          }}{{ salida.anulado ? ' · Anulada' : '' }}
        </span>
        <span v-if="salida.nota" class="salida__nota">{{ salida.nota }}</span>
      </span>
      <button
        v-if="!salida.anulado"
        type="button"
        class="salida__anular"
        :aria-label="`Anular la salida de ${describirItems(salida.items)}`"
        @click="emit('anular', salida)"
      >
        Anular
      </button>
    </li>
  </ul>
</template>

<style scoped>
.sin-salidas {
  color: var(--texto-suave);
}

.salidas {
  margin: 0;
  padding: 0;
  overflow: hidden;
  background: var(--crema-claro);
  border-radius: var(--redondeo-grande);
  box-shadow: var(--sombra);
  list-style: none;
}

.salida {
  display: flex;
  align-items: center;
  gap: var(--espacio-3);
  padding: var(--espacio-3) var(--espacio-4);
}

.salida + .salida {
  border-top: 1px solid var(--crema-borde);
}

.salida__hora {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
  font-variant-numeric: tabular-nums;
}

.salida__texto {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-width: 0;
}

.salida__items {
  font-weight: 600;
  overflow-wrap: anywhere;
}

.salida__datos,
.salida__nota {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
}

.salida__nota {
  font-style: italic;
  overflow-wrap: anywhere;
}

.salida__anular {
  min-height: 2.5rem;
  padding: 0 var(--espacio-3);
  background: none;
  border: 2px solid var(--crema-borde);
  border-radius: var(--redondeo);
  font-size: var(--tamano-chico);
  font-weight: 600;
  cursor: pointer;
}

.salida__anular:hover {
  border-color: var(--rojo-fuerte);
  color: var(--rojo-oscuro);
}

/* Anulada: queda a la vista (no se borra), pero tachada y en gris. */
.salida--anulada .salida__items {
  color: var(--texto-suave);
  text-decoration: line-through;
}
</style>
