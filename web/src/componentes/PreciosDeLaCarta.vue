<script setup lang="ts">
/** Los dos precios de algo de la carta. Si son iguales, uno solo. */
import { computed } from 'vue'

import { formatearPrecio } from '@/utilidades/formato'

const props = defineProps<{ efectivo: number; transferencia: number | null }>()

const iguales = computed(() => props.efectivo === props.transferencia)
</script>

<template>
  <dl class="precios">
    <template v-if="iguales">
      <dt class="precios__oculto">Precio</dt>
      <dd class="precios__valor">{{ formatearPrecio(efectivo) }}</dd>
    </template>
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
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: var(--espacio-1) var(--espacio-4);
  margin: 0;
  text-align: right;
}

.precios__par {
  display: flex;
  flex-direction: column;
}

.precios dt {
  color: var(--texto-suave);
  font-size: 0.75rem;
}

.precios dd {
  margin: 0;
}

.precios__valor {
  font-weight: 700;
  white-space: nowrap;
}

.precios__no {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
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
