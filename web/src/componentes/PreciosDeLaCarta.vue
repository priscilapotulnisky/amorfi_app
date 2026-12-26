<script setup lang="ts">
/** Los dos precios de algo de la carta. Si son iguales, uno solo. */
import { computed } from 'vue'

import { formatearPrecio } from '@/utilidades/formato'

const props = defineProps<{ efectivo: number; transferencia: number | null }>()

const iguales = computed(() => props.efectivo === props.transferencia)
</script>

<template>
  <!--
    Dos columnas de ancho fijo (efectivo y transferencia), iguales en todas las filas:
    así los precios quedan rectos, uno debajo del otro. Si los dos precios son iguales,
    se muestra uno solo, en la columna de la derecha.
  -->
  <dl class="precios">
    <div v-if="iguales" class="precios__par precios__par--unico">
      <dt class="precios__oculto">Precio</dt>
      <dd class="precios__valor">{{ formatearPrecio(efectivo) }}</dd>
    </div>
    <template v-else>
      <div class="precios__par">
        <dt>Efectivo</dt>
        <dd class="precios__valor">{{ formatearPrecio(efectivo) }}</dd>
      </div>
      <div class="precios__par">
        <dt>Transf.</dt>
        <dd v-if="transferencia !== null" class="precios__valor">
          {{ formatearPrecio(transferencia) }}
        </dd>
        <dd v-else class="precios__no">Solo efectivo</dd>
      </div>
    </template>
  </dl>
</template>

<style scoped>
.precios {
  --ancho-de-columna: 5.25rem;

  display: grid;
  flex-shrink: 0;
  grid-template-columns: repeat(2, var(--ancho-de-columna));
  column-gap: var(--espacio-2);
  margin: 0;
  text-align: right;
}

.precios__par {
  display: flex;
  flex-direction: column;
  justify-content: flex-end;
}

/* El precio único va en la columna de la derecha (la de transferencia). */
.precios__par--unico {
  grid-column: 2;
}

.precios dt {
  color: var(--texto-suave);
  font-size: 0.75rem;
}

.precios dd {
  margin: 0;
}

.precios__valor {
  font-size: var(--tamano-chico);
  font-weight: 700;
  /* Todos los números del mismo ancho: así las cifras quedan alineadas. */
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

.precios__no {
  color: var(--texto-suave);
  font-size: 0.75rem;
}

/* Pantallas más anchas: columnas y números un poco más grandes. */
@media (width >= 48rem) {
  .precios {
    --ancho-de-columna: 6.5rem;

    column-gap: var(--espacio-3);
  }

  .precios__valor {
    font-size: var(--tamano-normal);
  }
}

/* Visible solo para lectores de pantalla. */
.precios__oculto {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip-path: inset(50%);
}
</style>
