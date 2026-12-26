<script setup lang="ts">
/*
  La pantalla de vender. Primero se fija si hay una caja abierta: sin caja no se vende,
  así que si no hay, muestra el formulario para abrirla.
  (El armado del pedido y el cobro se suman en los próximos pasos.)
*/
import { onMounted, ref } from 'vue'

import AperturaDeCaja from '@/componentes/AperturaDeCaja.vue'
import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseTarjeta from '@/componentes/BaseTarjeta.vue'
import { ErrorDeApi } from '@/servicios/api'
import { consultarCajaAbierta, type Caja } from '@/servicios/caja'
import { formatearPrecio } from '@/utilidades/formato'

const caja = ref<Caja | null>(null)
const cargando = ref(true)
const error = ref('')

async function cargar() {
  cargando.value = true
  error.value = ''
  try {
    caja.value = await consultarCajaAbierta()
  } catch (e) {
    error.value = e instanceof ErrorDeApi ? e.message : 'No se pudo revisar la caja.'
  } finally {
    cargando.value = false
  }
}

onMounted(cargar)
</script>

<template>
  <div class="vender">
    <h1 class="vender__titulo">Vender</h1>

    <p v-if="cargando" class="vender__estado" role="status">Revisando la caja…</p>

    <div v-else-if="error" class="vender__error">
      <BaseAviso tipo="error">{{ error }}</BaseAviso>
      <BaseBoton variante="secundario" @click="cargar">Reintentar</BaseBoton>
    </div>

    <AperturaDeCaja v-else-if="!caja" @abierta="caja = $event" />

    <BaseTarjeta v-else>
      <p>
        Caja abierta. Arrancó con {{ formatearPrecio(caja.efectivo_inicial) }} en efectivo y
        {{ formatearPrecio(caja.transferencia_inicial) }} en Mercado Pago.
      </p>
      <p class="vender__estado">Acá va a ir el armado del pedido (próximo paso).</p>
    </BaseTarjeta>
  </div>
</template>

<style scoped>
.vender {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-5);
}

.vender__titulo {
  font-size: var(--tamano-titulo);
}

.vender__estado {
  color: var(--texto-suave);
}

.vender__error {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--espacio-3);
}
</style>
