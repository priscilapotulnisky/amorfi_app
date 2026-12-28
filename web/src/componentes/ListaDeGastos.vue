<script setup lang="ts">
/**
 * Los gastos de una caja (o sus ingresos, con tipo="ingreso"), del más nuevo al más viejo,
 * con su hora, medio y monto.
 * Los anulados quedan a la vista, tachados. Con "anulables", cada vigente tiene su
 * botón "Anular" (avisa con el evento; la confirmación la pide quien la usa).
 */
import { computed } from 'vue'

import type { Gasto } from '@/servicios/caja'
import { formatearHora, formatearPrecio } from '@/utilidades/formato'

const props = withDefaults(
  defineProps<{ gastos: Gasto[]; anulables?: boolean; tipo?: 'gasto' | 'ingreso' }>(),
  { anulables: false, tipo: 'gasto' },
)
const emit = defineEmits<{ anular: [gasto: Gasto] }>()

const ordenados = computed(() => [...props.gastos].reverse())

const TEXTO_DEL_MEDIO = { efectivo: 'Efectivo', transferencia: 'Mercado Pago' } as const
</script>

<template>
  <p v-if="!gastos.length" class="sin-gastos">
    {{ tipo === 'gasto' ? 'No hay gastos.' : 'No hay ingresos.' }}
  </p>
  <ul v-else class="gastos">
    <li
      v-for="gasto in ordenados"
      :key="gasto.id"
      class="gasto"
      :class="{ 'gasto--anulado': gasto.anulado }"
    >
      <span class="gasto__hora">{{ formatearHora(gasto.creado_en) }}</span>
      <span class="gasto__texto">
        <span class="gasto__descripcion">{{ gasto.descripcion }}</span>
        <span class="gasto__medio">
          {{ TEXTO_DEL_MEDIO[gasto.medio] }}{{ gasto.anulado ? ' · Anulado' : '' }}
        </span>
      </span>
      <span class="gasto__monto">{{ formatearPrecio(gasto.monto) }}</span>
      <button
        v-if="anulables && !gasto.anulado"
        type="button"
        class="gasto__anular"
        :aria-label="`Anular ${tipo} ${gasto.descripcion}`"
        @click="emit('anular', gasto)"
      >
        Anular
      </button>
    </li>
  </ul>
</template>

<style scoped>
.sin-gastos {
  color: var(--texto-suave);
}

.gastos {
  margin: 0;
  padding: 0;
  overflow: hidden;
  background: var(--crema-claro);
  border-radius: var(--redondeo-grande);
  box-shadow: var(--sombra);
  list-style: none;
}

.gasto {
  display: flex;
  align-items: center;
  gap: var(--espacio-3);
  padding: var(--espacio-3) var(--espacio-4);
}

.gasto + .gasto {
  border-top: 1px solid var(--crema-borde);
}

.gasto__hora {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
  font-variant-numeric: tabular-nums;
}

.gasto__texto {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-width: 0;
}

.gasto__descripcion {
  font-weight: 600;
  overflow-wrap: anywhere;
}

.gasto__medio {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
}

.gasto__monto {
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

.gasto__anular {
  min-height: 2.5rem;
  padding: 0 var(--espacio-3);
  background: none;
  border: 2px solid var(--crema-borde);
  border-radius: var(--redondeo);
  font-size: var(--tamano-chico);
  font-weight: 600;
  cursor: pointer;
}

.gasto__anular:hover {
  border-color: var(--rojo-fuerte);
  color: var(--rojo-oscuro);
}

/* Anulado: queda a la vista (no se borra), pero tachado y en gris. */
.gasto--anulado .gasto__descripcion,
.gasto--anulado .gasto__monto {
  color: var(--texto-suave);
  text-decoration: line-through;
}
</style>
