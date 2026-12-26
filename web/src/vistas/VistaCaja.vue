<script setup lang="ts">
/*
  La caja del día: sus números y cuánto debería haber en cada medio. Si no hay ninguna
  abierta, deja abrirla. La ven y la manejan los dos roles.
  (Los gastos y el cierre se suman en los próximos pasos.)
*/
import { onMounted, ref } from 'vue'

import AperturaDeCaja from '@/componentes/AperturaDeCaja.vue'
import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseTarjeta from '@/componentes/BaseTarjeta.vue'
import ResumenDeCaja from '@/componentes/ResumenDeCaja.vue'
import { ErrorDeApi } from '@/servicios/api'
import { consultarCajaAbierta, type Caja } from '@/servicios/caja'
import { formatearFechaYHora } from '@/utilidades/formato'

const caja = ref<Caja | null>(null)
const cargando = ref(true)
const error = ref('')

async function cargar() {
  cargando.value = true
  error.value = ''
  try {
    caja.value = await consultarCajaAbierta()
  } catch (e) {
    error.value = e instanceof ErrorDeApi ? e.message : 'No se pudo cargar la caja.'
  } finally {
    cargando.value = false
  }
}

onMounted(cargar)
</script>

<template>
  <div class="caja">
    <h1 class="caja__titulo">Caja</h1>

    <p v-if="cargando" class="caja__estado" role="status">Cargando la caja…</p>

    <div v-else-if="error" class="caja__error">
      <BaseAviso tipo="error">{{ error }}</BaseAviso>
      <BaseBoton variante="secundario" @click="cargar">Reintentar</BaseBoton>
    </div>

    <AperturaDeCaja v-else-if="!caja" @abierta="caja = $event" />

    <BaseTarjeta v-else class="caja__tarjeta">
      <div class="caja__encabezado">
        <h2 class="caja__subtitulo">Caja abierta</h2>
        <span class="caja__desde">desde {{ formatearFechaYHora(caja.abierta_en) }}</span>
      </div>
      <ResumenDeCaja :caja="caja" />
      <BaseBoton variante="secundario" @click="cargar">Actualizar</BaseBoton>
    </BaseTarjeta>
  </div>
</template>

<style scoped>
.caja {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-5);
  max-width: 40rem;
}

.caja__titulo {
  font-size: var(--tamano-titulo);
}

.caja__estado {
  color: var(--texto-suave);
}

.caja__error {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--espacio-3);
}

.caja__tarjeta {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--espacio-4);
}

.caja__encabezado {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: var(--espacio-2) var(--espacio-3);
}

.caja__subtitulo {
  font-size: var(--tamano-grande);
}

.caja__desde {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
}

.caja__tarjeta :deep(.resumen) {
  align-self: stretch;
}
</style>
