<script setup lang="ts">
/**
 * Abrir la caja de la jornada: con cuánto efectivo y cuánta plata en Mercado Pago se
 * empieza. Lo puede hacer cualquier usuario. Sin caja abierta no se puede vender.
 */
import { reactive, ref } from 'vue'

import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseCampo from '@/componentes/BaseCampo.vue'
import BaseTarjeta from '@/componentes/BaseTarjeta.vue'
import { ErrorDeApi } from '@/servicios/api'
import { abrirCaja, consultarCajaAbierta, type Caja } from '@/servicios/caja'
import { leerMonto } from '@/utilidades/productos'

const emit = defineEmits<{ abierta: [caja: Caja] }>()

const formulario = reactive({ efectivo: '', transferencia: '' })
const errores = ref<{ efectivo?: string; transferencia?: string }>({})
const errorGeneral = ref('')
const abriendo = ref(false)

async function abrir() {
  errorGeneral.value = ''
  const efectivo = leerMonto(formulario.efectivo)
  const transferencia = leerMonto(formulario.transferencia)
  const mensaje = 'Un monto en pesos, sin centavos (puede ser 0).'
  errores.value = {
    ...(efectivo === null && { efectivo: mensaje }),
    ...(transferencia === null && { transferencia: mensaje }),
  }
  if (efectivo === null || transferencia === null) return

  abriendo.value = true
  try {
    emit('abierta', await abrirCaja(efectivo, transferencia))
  } catch (error) {
    if (error instanceof ErrorDeApi && error.codigo === 'caja_ya_abierta') {
      // Otra persona la abrió recién: se sigue con esa.
      const abierta = await consultarCajaAbierta().catch(() => null)
      if (abierta) return emit('abierta', abierta)
    }
    errorGeneral.value =
      error instanceof ErrorDeApi ? error.message : 'Algo salió mal. Probá de nuevo.'
  } finally {
    abriendo.value = false
  }
}
</script>

<template>
  <BaseTarjeta class="apertura">
    <h2 class="apertura__titulo">Abrir la caja</h2>
    <p class="apertura__nota">
      No hay ninguna caja abierta. Para empezar a vender, anotá con cuánto arranca el día.
    </p>

    <form class="apertura__formulario" novalidate @submit.prevent="abrir">
      <BaseAviso v-if="errorGeneral" tipo="error">{{ errorGeneral }}</BaseAviso>

      <div class="apertura__montos">
        <BaseCampo
          v-model="formulario.efectivo"
          etiqueta="Efectivo en la caja"
          teclado="numeric"
          requerido
          :error="errores.efectivo"
        />
        <BaseCampo
          v-model="formulario.transferencia"
          etiqueta="Saldo en Mercado Pago"
          teclado="numeric"
          requerido
          :error="errores.transferencia"
        />
      </div>

      <BaseBoton tipo="submit" :cargando="abriendo">Abrir caja</BaseBoton>
    </form>
  </BaseTarjeta>
</template>

<style scoped>
.apertura {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-3);
  max-width: 32rem;
}

.apertura__titulo {
  font-size: var(--tamano-grande);
}

.apertura__nota {
  color: var(--texto-suave);
}

.apertura__formulario {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--espacio-4);
}

.apertura__montos {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(12rem, 1fr));
  gap: var(--espacio-4);
  width: 100%;
}
</style>
