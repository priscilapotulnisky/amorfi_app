<script setup lang="ts">
/*
  El historial, en dos pestañas: las ventas (de un día, o de una caja) y las cajas.
  Desde una caja, "Ver sus ventas" pasa a la pestaña de ventas filtrada por esa caja.
  Lo ven los dos roles.
*/
import { ref } from 'vue'

import HistorialDeCajas from '@/componentes/HistorialDeCajas.vue'
import HistorialDeVentas from '@/componentes/HistorialDeVentas.vue'
import type { Caja } from '@/servicios/caja'

type Pestana = 'ventas' | 'cajas'

const PESTANAS: { pestana: Pestana; texto: string }[] = [
  { pestana: 'ventas', texto: 'Ventas' },
  { pestana: 'cajas', texto: 'Cajas' },
]

const pestana = ref<Pestana>('ventas')
// La caja cuyas ventas se están mirando (o null: las ventas se ven por día).
const cajaFiltrada = ref<Caja | null>(null)

function verVentasDe(caja: Caja) {
  cajaFiltrada.value = caja
  pestana.value = 'ventas'
}
</script>

<template>
  <div class="historial">
    <h1 class="historial__titulo">Historial</h1>

    <div class="pestanas" role="tablist" aria-label="Qué ver">
      <button
        v-for="opcion in PESTANAS"
        :id="`pestana-${opcion.pestana}`"
        :key="opcion.pestana"
        type="button"
        role="tab"
        class="pestanas__opcion"
        :class="{ 'pestanas__opcion--elegida': pestana === opcion.pestana }"
        :aria-selected="pestana === opcion.pestana"
        aria-controls="panel-del-historial"
        @click="pestana = opcion.pestana"
      >
        {{ opcion.texto }}
      </button>
    </div>

    <div id="panel-del-historial" role="tabpanel" :aria-labelledby="`pestana-${pestana}`">
      <HistorialDeVentas
        v-if="pestana === 'ventas'"
        :caja="cajaFiltrada"
        @quitar-caja="cajaFiltrada = null"
      />
      <HistorialDeCajas v-else @ver-ventas="verVentasDe" />
    </div>
  </div>
</template>

<style scoped>
.historial {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-5);
  max-width: 48rem;
}

.historial__titulo {
  font-size: var(--tamano-titulo);
}

.pestanas {
  display: inline-grid;
  grid-auto-columns: 1fr;
  grid-auto-flow: column;
  align-self: flex-start;
  padding: var(--espacio-1);
  background: var(--crema);
  border-radius: var(--redondeo);
}

.pestanas__opcion {
  min-height: 2.5rem;
  padding: 0 var(--espacio-5);
  background: none;
  border: none;
  border-radius: calc(var(--redondeo) - 2px);
  color: var(--texto-suave);
  font-weight: 600;
  cursor: pointer;
}

.pestanas__opcion--elegida {
  background: var(--crema-claro);
  box-shadow: var(--sombra);
  color: var(--texto);
}
</style>
