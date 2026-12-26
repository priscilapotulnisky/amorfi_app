<script setup lang="ts">
/**
 * Cobrar el pedido: el descuento (opcional), cómo se paga, el cliente y la nota
 * (opcionales) y el botón que registra la venta.
 * Por defecto se paga todo con el medio elegido; "Dividir el pago" deja poner cuánto
 * va en efectivo y el resto va por transferencia. Con precios de crédito, lo que se
 * escribe en efectivo y en transferencia, y el resto va con crédito.
 * Si hay una parte en efectivo, "Paga con" calcula el vuelto (solo se muestra, no se guarda).
 * "Guardar sin cobrar" lo deja como pedido por cobrar (para cuando todavía no se sabe cómo
 * van a pagar). Si el pedido en pantalla ya estaba guardado, se guardan los cambios y, al
 * cobrar, primero se guardan los cambios y después se cobra ese pedido.
 */
import { computed, ref } from 'vue'

import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseCampo from '@/componentes/BaseCampo.vue'
import { usePedido } from '@/almacenes/pedido'
import { ErrorDeApi } from '@/servicios/api'
import {
  cobrarPedido,
  editarPedido,
  guardarPedido,
  type DatosDePedido,
  type Pedido,
} from '@/servicios/pedidos'
import { registrarVenta, type Cotizacion, type Venta } from '@/servicios/ventas'
import { calcularVuelto, repartirPagos } from '@/utilidades/cobro'
import { formatearPrecio } from '@/utilidades/formato'

const props = defineProps<{
  cotizacion: Cotizacion | null
  listo: boolean // el total está calculado para el pedido como está ahora
  hayCaja: boolean // sin caja abierta se puede guardar, pero no cobrar
}>()
const emit = defineEmits<{
  vendida: [venta: Venta, vuelto: number | null]
  guardado: [pedido: Pedido]
  sinCaja: []
}>()

// Los mismos topes que controla la API.
const LARGO_MAXIMO_CLIENTE = 100
const LARGO_MAXIMO_NOTA = 300

const pedido = usePedido()
const dividir = ref(false)
const efectivoEscrito = ref('')
const transferenciaEscrita = ref('') // solo con crédito
const pagaConEscrito = ref('')
const cobrando = ref(false)
const guardando = ref(false)
const error = ref('')

const total = computed(() => props.cotizacion?.total ?? 0)

const conCredito = computed(() => pedido.medio === 'credito')

/** Cuánto se paga en cada medio (o null si lo escrito no cierra) y los errores. */
const reparto = computed(() =>
  repartirPagos(pedido.medio, total.value, dividir.value, {
    efectivo: efectivoEscrito.value,
    transferencia: transferenciaEscrita.value,
  }),
)
const pagos = computed(() => reparto.value.pagos)

/** "Paga con" aparece solo si hay algo que cobrar en efectivo. */
const enEfectivo = computed(() => pagos.value?.efectivo ?? 0)
const vuelto = computed(() =>
  enEfectivo.value > 0 ? calcularVuelto(pagaConEscrito.value, enEfectivo.value) : null,
)

const errorDelVuelto = computed(() => {
  if (vuelto.value?.estado === 'invalido') return 'Un monto en pesos, sin centavos.'
  if (vuelto.value?.estado === 'falta') return `Faltan ${formatearPrecio(vuelto.value.monto)}.`
  return undefined
})

const puedeCobrar = computed(
  () =>
    props.hayCaja &&
    props.listo &&
    props.cotizacion !== null &&
    pagos.value !== null &&
    !errorDelVuelto.value,
)

/** Los ítems, el cliente y la nota, como se guardan en un pedido por cobrar. */
function datosDelPedido(): DatosDePedido {
  return {
    items: pedido.itemsParaLaApi,
    cliente: pedido.cliente.trim() || null,
    nota: pedido.nota.trim() || null,
  }
}

/** Después de cobrar o guardar: todo listo para el pedido siguiente. */
function empezarDeNuevo() {
  pedido.reiniciar()
  dividir.value = false
  efectivoEscrito.value = ''
  transferenciaEscrita.value = ''
  pagaConEscrito.value = ''
}

/** Una venta nueva, o el pedido guardado (con los cambios que se le hayan hecho). */
async function registrar(cobro: {
  pagado_efectivo: number
  pagado_transferencia: number
  pagado_credito: number
}): Promise<Venta> {
  const datos = { medio_de_precios: pedido.medio, ...cobro, descuento: pedido.descuento ?? 0 }
  const id = pedido.pedidoGuardado
  if (id === null) return registrarVenta({ ...datos, ...datosDelPedido() })
  await editarPedido(id, datosDelPedido())
  return (await cobrarPedido(id, datos)).venta
}

async function cobrar() {
  if (!puedeCobrar.value || !pagos.value) return
  error.value = ''
  cobrando.value = true
  try {
    const venta = await registrar({
      pagado_efectivo: pagos.value.efectivo,
      pagado_transferencia: pagos.value.transferencia,
      pagado_credito: pagos.value.credito,
    })
    const vueltoADar = vuelto.value?.estado === 'vuelto' ? vuelto.value.monto : null
    empezarDeNuevo()
    emit('vendida', venta, vueltoADar)
  } catch (e) {
    // El pedido no se pierde: se puede corregir y volver a cobrar.
    if (e instanceof ErrorDeApi && e.codigo === 'no_hay_caja_abierta') return emit('sinCaja')
    error.value = e instanceof ErrorDeApi ? e.message : 'No se pudo registrar la venta.'
  } finally {
    cobrando.value = false
  }
}

/** Lo deja anotado sin cobrar (no hace falta saber cómo van a pagar). */
async function guardar() {
  error.value = ''
  guardando.value = true
  try {
    const id = pedido.pedidoGuardado
    const guardado =
      id === null ? await guardarPedido(datosDelPedido()) : await editarPedido(id, datosDelPedido())
    empezarDeNuevo()
    emit('guardado', guardado)
  } catch (e) {
    error.value = e instanceof ErrorDeApi ? e.message : 'No se pudo guardar el pedido.'
  } finally {
    guardando.value = false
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
      <span v-if="conCredito">
        Dividir el pago (parte en efectivo o transferencia y el resto con crédito)
      </span>
      <span v-else>Dividir el pago (parte en efectivo y parte por transferencia)</span>
    </label>

    <div v-if="dividir" class="cobro__division">
      <BaseCampo
        v-model="efectivoEscrito"
        :etiqueta="conCredito ? 'En efectivo (opcional)' : 'En efectivo'"
        teclado="numeric"
        :error="reparto.errores.efectivo"
      />
      <BaseCampo
        v-if="conCredito"
        v-model="transferenciaEscrita"
        etiqueta="Por transferencia (opcional)"
        teclado="numeric"
        :error="reparto.errores.transferencia"
      />
      <p class="cobro__resto">
        {{ conCredito ? 'Con crédito:' : 'Por transferencia:' }}
        <strong>{{
          pagos ? formatearPrecio(conCredito ? pagos.credito : pagos.transferencia) : '—'
        }}</strong>
      </p>
    </div>

    <div v-if="vuelto" class="cobro__vuelto">
      <BaseCampo
        v-model="pagaConEscrito"
        etiqueta="Paga con (opcional)"
        teclado="numeric"
        :error="errorDelVuelto"
      />
      <p v-if="vuelto.estado === 'vuelto'" class="cobro__vuelto-monto" role="status">
        <template v-if="vuelto.monto > 0">
          Vuelto: <strong>{{ formatearPrecio(vuelto.monto) }}</strong>
        </template>
        <template v-else>Sin vuelto</template>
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
    <p v-if="!hayCaja" class="cobro__sin-caja">
      Para cobrar, primero abrí la caja. Mientras tanto, se puede guardar sin cobrar.
    </p>

    <BaseBoton tipo="submit" bloque :cargando="cobrando" :deshabilitado="!puedeCobrar || guardando">
      {{ listo && cotizacion ? `Cobrar ${formatearPrecio(cotizacion.total)}` : 'Cobrar' }}
    </BaseBoton>
    <BaseBoton
      variante="secundario"
      bloque
      :cargando="guardando"
      :deshabilitado="cobrando"
      @click="guardar"
    >
      {{ pedido.pedidoGuardado === null ? 'Guardar sin cobrar' : 'Guardar cambios' }}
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

.cobro__vuelto {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-2);
}

.cobro__vuelto-monto {
  padding: var(--espacio-2) var(--espacio-3);
  border-radius: var(--redondeo);
  background: var(--verde-suave);
  color: var(--verde);
  font-size: var(--tamano-grande);
  font-variant-numeric: tabular-nums;
}

.cobro__sin-caja {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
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
