<script setup lang="ts">
/**
 * El detalle de una venta: qué se vendió y a cuánto, las promos, el descuento, cómo se
 * pagó, el cliente y la nota. Deja anularla o corregirla (con confirmación, en la misma
 * ventana). Corregir = anularla y cargarla en Vender para cobrarla de nuevo con los cambios
 * (de eso se encarga quien abre la ventana). La API rechaza las dos si su caja ya se
 * cerró: se muestra el motivo.
 */
import { ref } from 'vue'

import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseVentana from '@/componentes/BaseVentana.vue'
import { useImpresion } from '@/almacenes/impresion'
import { ErrorDeApi } from '@/servicios/api'
import { listarProductos, type Producto } from '@/servicios/catalogo'
import { anularVenta, type MedioDePrecios, type Venta } from '@/servicios/ventas'
import { nombreConForma } from '@/utilidades/carta'
import { comandaDeVenta } from '@/utilidades/comanda'
import { formatearFechaYHora, formatearPrecio } from '@/utilidades/formato'

const props = defineProps<{
  venta: Venta
  hayPedidoEnPantalla?: boolean // algo a medio armar en Vender: corregir lo pisaría
}>()
const emit = defineEmits<{ anulada: [venta: Venta]; corregida: [venta: Venta]; cerrar: [] }>()

const PRECIOS_DE: Record<MedioDePrecios, string> = {
  efectivo: 'efectivo',
  transferencia: 'transferencia',
  credito: 'crédito',
}

const impresion = useImpresion()
const preparandoComanda = ref(false)

/**
 * Imprime la comanda. Para agrupar por categoría hace falta la carta: se pide en el momento.
 * Si no se puede, sale igual (todo en "Otros").
 */
async function imprimir() {
  preparandoComanda.value = true
  let carta: Producto[] = []
  try {
    carta = await listarProductos()
  } catch {
    // Sin la carta no se sabe la categoría, pero la cocina igual necesita la comanda.
  } finally {
    preparandoComanda.value = false
  }
  await impresion.imprimirComanda(comandaDeVenta(props.venta, carta))
}

// Qué se está por confirmar: anular la venta o corregirla (null: nada).
const confirmando = ref<'anular' | 'corregir' | null>(null)
const anulando = ref(false)
const error = ref('')

async function anular() {
  const corregir = confirmando.value === 'corregir'
  error.value = ''
  anulando.value = true
  try {
    const anulada = await anularVenta(props.venta.id)
    if (corregir) emit('corregida', anulada)
    else emit('anulada', anulada)
  } catch (e) {
    error.value = e instanceof ErrorDeApi ? e.message : 'No se pudo anular la venta.'
    confirmando.value = null
  } finally {
    anulando.value = false
  }
}
</script>

<template>
  <BaseVentana
    :titulo="`Venta de las ${formatearFechaYHora(venta.creada_en)}`"
    @cerrar="emit('cerrar')"
  >
    <div class="detalle">
      <BaseAviso v-if="venta.anulada" tipo="error">
        Anulada{{ venta.anulada_en ? ` el ${formatearFechaYHora(venta.anulada_en)}` : '' }}. No
        cuenta en la caja.
      </BaseAviso>

      <table class="detalle__tabla">
        <caption class="detalle__oculto">
          Lo vendido
        </caption>
        <thead class="detalle__oculto">
          <tr>
            <th scope="col">Cantidad</th>
            <th scope="col">Ítem</th>
            <th scope="col">Importe</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in venta.items" :key="item.id">
            <td class="detalle__cantidad">{{ item.cantidad }}×</td>
            <td>
              {{ nombreConForma(item.nombre, item.forma) }}
              <span v-if="item.cantidad > 1" class="detalle__unitario">
                ({{ formatearPrecio(item.precio_unitario) }} c/u)
              </span>
            </td>
            <td class="detalle__importe">{{ formatearPrecio(item.subtotal) }}</td>
          </tr>
        </tbody>
      </table>

      <dl class="detalle__totales">
        <div class="detalle__fila">
          <dt>Subtotal</dt>
          <dd>{{ formatearPrecio(venta.subtotal) }}</dd>
        </div>
        <div
          v-for="promo in venta.promos_aplicadas"
          :key="promo.promo_id"
          class="detalle__fila detalle__fila--promo"
        >
          <dt>{{ promo.nombre }}{{ promo.veces > 1 ? ` (×${promo.veces})` : '' }}</dt>
          <dd>− {{ formatearPrecio(promo.ahorro) }}</dd>
        </div>
        <div v-if="venta.descuento" class="detalle__fila">
          <dt>Descuento</dt>
          <dd>− {{ formatearPrecio(venta.descuento) }}</dd>
        </div>
        <div class="detalle__fila detalle__fila--total">
          <dt>Total</dt>
          <dd>{{ formatearPrecio(venta.total) }}</dd>
        </div>
        <div v-if="venta.pagado_efectivo" class="detalle__fila detalle__fila--pago">
          <dt>Pagó en efectivo</dt>
          <dd>{{ formatearPrecio(venta.pagado_efectivo) }}</dd>
        </div>
        <div v-if="venta.pagado_transferencia" class="detalle__fila detalle__fila--pago">
          <dt>Pagó por Mercado Pago</dt>
          <dd>{{ formatearPrecio(venta.pagado_transferencia) }}</dd>
        </div>
        <div v-if="venta.pagado_credito" class="detalle__fila detalle__fila--pago">
          <dt>Pagó con crédito</dt>
          <dd>{{ formatearPrecio(venta.pagado_credito) }}</dd>
        </div>
      </dl>

      <p class="detalle__nota">
        Precios de {{ PRECIOS_DE[venta.medio_de_precios] }}
        <template v-if="venta.cliente"> · Cliente: {{ venta.cliente }}</template>
      </p>
      <p v-if="venta.nota" class="detalle__nota">Nota: {{ venta.nota }}</p>

      <BaseAviso v-if="error" tipo="error">{{ error }}</BaseAviso>

      <div v-if="confirmando" class="detalle__confirmacion" role="group" aria-label="Confirmar">
        <p v-if="confirmando === 'anular'">
          ¿Anular esta venta de <strong>{{ formatearPrecio(venta.total) }}</strong>? Deja de contar
          en la caja y lo que llevaba stock vuelve al stock.
        </p>
        <p v-else>
          ¿Corregir esta venta de <strong>{{ formatearPrecio(venta.total) }}</strong>? Se anula
          (queda registrada como anulada y el stock vuelve) y se carga en Vender para cambiar lo que
          haga falta y cobrarla de nuevo.
        </p>
        <div class="detalle__acciones">
          <BaseBoton variante="secundario" @click="confirmando = null">Volver</BaseBoton>
          <BaseBoton variante="peligro" :cargando="anulando" @click="anular">
            {{ confirmando === 'anular' ? 'Sí, anular' : 'Sí, corregir' }}
          </BaseBoton>
        </div>
      </div>

      <p v-else-if="!venta.anulada && hayPedidoEnPantalla" class="detalle__nota">
        Para corregirla, primero guardá, cobrá o vaciá el pedido que está en Vender.
      </p>

      <div v-if="!confirmando" class="detalle__acciones">
        <BaseBoton v-if="!venta.anulada" variante="peligro" @click="confirmando = 'anular'">
          Anular venta
        </BaseBoton>
        <BaseBoton
          v-if="!venta.anulada"
          variante="secundario"
          :deshabilitado="hayPedidoEnPantalla"
          @click="confirmando = 'corregir'"
        >
          Corregir
        </BaseBoton>
        <BaseBoton
          v-if="!venta.anulada"
          variante="secundario"
          :cargando="preparandoComanda"
          @click="imprimir"
        >
          Imprimir comanda
        </BaseBoton>
        <BaseBoton variante="secundario" @click="emit('cerrar')">Cerrar</BaseBoton>
      </div>
    </div>
  </BaseVentana>
</template>

<style scoped>
.detalle {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-4);
}

.detalle__tabla {
  width: 100%;
  border-collapse: collapse;
  font-variant-numeric: tabular-nums;
}

.detalle__tabla td {
  padding: var(--espacio-2) 0;
  vertical-align: top;
}

.detalle__tabla tr + tr td {
  border-top: 1px solid var(--crema-borde);
}

.detalle__cantidad {
  width: 2.5rem;
  font-weight: 700;
}

.detalle__unitario {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
}

.detalle__importe {
  text-align: right;
  white-space: nowrap;
}

.detalle__totales {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-1);
  margin: 0;
  padding-top: var(--espacio-3);
  border-top: 2px solid var(--crema-borde);
}

.detalle__fila {
  display: flex;
  justify-content: space-between;
  gap: var(--espacio-3);
  font-variant-numeric: tabular-nums;
}

.detalle__fila dd {
  margin: 0;
}

.detalle__fila--promo {
  color: var(--verde);
}

.detalle__fila--total {
  font-size: var(--tamano-grande);
  font-weight: 700;
}

.detalle__fila--pago {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
}

.detalle__nota {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
  overflow-wrap: anywhere;
}

.detalle__confirmacion {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-3);
  padding: var(--espacio-4);
  background: var(--rojo-suave);
  border-radius: var(--redondeo);
}

.detalle__acciones {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: var(--espacio-3);
}

.detalle__oculto {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip-path: inset(50%);
}
</style>
