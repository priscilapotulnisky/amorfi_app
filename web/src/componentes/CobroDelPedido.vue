<script setup lang="ts">
/**
 * Cobrar el pedido: el descuento (opcional), cómo se paga, el cliente y la nota
 * (opcionales) y el botón que registra la venta.
 * Por defecto se paga todo con el medio elegido; "Dividir el pago" deja poner cuánto
 * va en efectivo y el resto va por transferencia.
 */
import { computed, ref } from 'vue'

import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseCampo from '@/componentes/BaseCampo.vue'
import { usePedido } from '@/almacenes/pedido'
import { ErrorDeApi } from '@/servicios/api'
import { registrarVenta, type Cotizacion, type Venta } from '@/servicios/ventas'
import { formatearPrecio } from '@/utilidades/formato'
import { leerMonto } from '@/utilidades/productos'

const props = defineProps<{
  cotizacion: Cotizacion | null
  listo: boolean // el total está calculado para el pedido como está ahora
}>()
const emit = defineEmits<{ vendida: [venta: Venta]; sinCaja: [] }>()

// Los mismos topes que controla la API.
const LARGO_MAXIMO_CLIENTE = 100
const LARGO_MAXIMO_NOTA = 300

const pedido = usePedido()
const dividir = ref(false)
const efectivoEscrito = ref('')
const cobrando = ref(false)
const error = ref('')

const total = computed(() => props.cotizacion?.total ?? 0)

/** Cuánto se paga en cada medio, o null si lo escrito no cierra. */
const pagos = computed(() => {
  if (!dividir.value) {
    return pedido.medio === 'efectivo'
      ? { efectivo: total.value, transferencia: 0 }
      : { efectivo: 0, transferencia: total.value }
  }
  const efectivo = leerMonto(efectivoEscrito.value)
  if (efectivo === null || efectivo > total.value) return null
  return { efectivo, transferencia: total.value - efectivo }
})

const errorDelPago = computed(() =>
  dividir.value && efectivoEscrito.value.trim() && !pagos.value
    ? `Un monto en pesos, hasta ${formatearPrecio(total.value)}.`
    : undefined,
)

const puedeCobrar = computed(() => props.listo && props.cotizacion !== null && pagos.value !== null)

async function cobrar() {
  if (!puedeCobrar.value || !pagos.value) return
  error.value = ''
  cobrando.value = true
  try {
    const venta = await registrarVenta({
      medio_de_precios: pedido.medio,
      items: pedido.itemsParaLaApi,
      pagado_efectivo: pagos.value.efectivo,
      pagado_transferencia: pagos.value.transferencia,
      descuento: pedido.descuento ?? 0,
      cliente: pedido.cliente.trim() || null,
      nota: pedido.nota.trim() || null,
    })
    pedido.reiniciar()
    dividir.value = false
    efectivoEscrito.value = ''
    emit('vendida', venta)
  } catch (e) {
    // El pedido no se pierde: se puede corregir y volver a cobrar.
    if (e instanceof ErrorDeApi && e.codigo === 'no_hay_caja_abierta') return emit('sinCaja')
    error.value = e instanceof ErrorDeApi ? e.message : 'No se pudo registrar la venta.'
  } finally {
    cobrando.value = false
  }
}
</script>

<template>
  <form class="cobro" novalidate @submit.prevent="cobrar">
    <BaseCampo
      v-model="pedido.descuentoEscrito"
      etiqueta="Descuento en pesos (opcional)"
      teclado="numeric"
      :error="pedido.descuento === null ? 'Un monto en pesos, sin centavos.' : undefined"
    />

    <label class="cobro__interruptor">
      <input v-model="dividir" type="checkbox" />
      <span>Dividir el pago (parte en efectivo y parte por transferencia)</span>
    </label>

    <div v-if="dividir" class="cobro__division">
      <BaseCampo
        v-model="efectivoEscrito"
        etiqueta="En efectivo"
        teclado="numeric"
        :error="errorDelPago"
      />
      <p class="cobro__resto">
        Por transferencia:
        <strong>{{ pagos ? formatearPrecio(pagos.transferencia) : '—' }}</strong>
      </p>
    </div>

    <details class="cobro__extras">
      <summary>Cliente y nota (opcional)</summary>
      <div class="cobro__extras-campos">
        <BaseCampo
          v-model="pedido.cliente"
          etiqueta="Cliente"
          :largo-maximo="LARGO_MAXIMO_CLIENTE"
        />
        <BaseCampo v-model="pedido.nota" etiqueta="Nota" :largo-maximo="LARGO_MAXIMO_NOTA" />
      </div>
    </details>

    <BaseAviso v-if="error" tipo="error">{{ error }}</BaseAviso>

    <BaseBoton tipo="submit" bloque :cargando="cobrando" :deshabilitado="!puedeCobrar">
      {{ listo && cotizacion ? `Cobrar ${formatearPrecio(cotizacion.total)}` : 'Cobrar' }}
    </BaseBoton>
  </form>
</template>

<style scoped>
.cobro {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-3);
}

.cobro__interruptor {
  display: flex;
  align-items: center;
  gap: var(--espacio-2);
  font-size: var(--tamano-chico);
  cursor: pointer;
}

.cobro__interruptor input {
  width: 1.25rem;
  height: 1.25rem;
  margin: 0;
  accent-color: var(--rojo-fuerte);
}

.cobro__division {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-2);
}

.cobro__resto {
  font-size: var(--tamano-chico);
  font-variant-numeric: tabular-nums;
}

.cobro__extras summary {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
  cursor: pointer;
}

.cobro__extras-campos {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-3);
  margin-top: var(--espacio-3);
}
</style>
