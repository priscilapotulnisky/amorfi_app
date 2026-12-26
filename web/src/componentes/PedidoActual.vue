<script setup lang="ts">
/**
 * El pedido que se está armando: cada producto con su cantidad, el medio de pago y el
 * total. El total lo calcula la API (con las promos), así es siempre el mismo que se
 * cobra: se pide un instante después del último cambio, no con cada clic.
 */
import { onBeforeUnmount, ref, watch } from 'vue'

import BaseAviso from '@/componentes/BaseAviso.vue'
import CobroDelPedido from '@/componentes/CobroDelPedido.vue'
import {
  conRecargoDeCredito,
  nombreDeLinea,
  precioSegunMedio,
  usePedido,
  type LineaDelPedido,
} from '@/almacenes/pedido'
import { ErrorDeApi } from '@/servicios/api'
import type { Pedido } from '@/servicios/pedidos'
import { cotizarVenta, type Cotizacion, type MedioDePrecios, type Venta } from '@/servicios/ventas'
import { formatearPrecio } from '@/utilidades/formato'

const props = defineProps<{ stock: Map<number, number>; hayCaja: boolean }>()
const emit = defineEmits<{
  vendida: [venta: Venta, vuelto: number | null]
  guardado: [pedido: Pedido]
  sinCaja: []
}>()

/** Cuánto se espera después del último cambio antes de pedir el total. */
const ESPERA_PARA_COTIZAR = 300

const pedido = usePedido()
const cotizacion = ref<Cotizacion | null>(null)
const calculando = ref(false)
const error = ref('')

// Crédito: los precios de transferencia + 10% (todo el pedido).
const MEDIOS: { medio: MedioDePrecios; texto: string }[] = [
  { medio: 'efectivo', texto: 'Efectivo' },
  { medio: 'transferencia', texto: 'Transferencia' },
  { medio: 'credito', texto: 'Crédito' },
]

/**
 * Cuántas unidades no están en stock y hay que armar en el momento (0 si alcanza o si
 * el producto no lleva stock). Al vender, la API las anota sola como producción.
 */
function seArman(linea: LineaDelPedido): number {
  if (linea.tipo !== 'producto') return 0
  const enStock = props.stock.get(linea.producto.id)
  return enStock === undefined ? 0 : Math.max(linea.cantidad - Math.max(enStock, 0), 0)
}

/**
 * El importe de una línea. Con el total ya calculado, el de la API (los ítems vienen en
 * el mismo orden). Mientras se calcula: el de un producto o un ítem libre es precio por
 * cantidad; el del miti miti tiene su regla de redondeo, así que se espera a la API.
 */
function importe(linea: LineaDelPedido, indice: number): string {
  const calculado = !calculando.value && cotizacion.value?.items[indice]
  if (calculado) return formatearPrecio(calculado.subtotal)
  if (linea.tipo === 'producto')
    return formatearPrecio(precioSegunMedio(linea.producto, pedido.medio) * linea.cantidad)
  if (linea.tipo === 'libre') {
    // Con crédito, el ítem libre también lleva el 10%.
    const precio = pedido.medio === 'credito' ? conRecargoDeCredito(linea.precio) : linea.precio
    return formatearPrecio(precio * linea.cantidad)
  }
  return '…'
}

let temporizador: ReturnType<typeof setTimeout> | undefined
// Cada pedido de total lleva un número: si llega la respuesta de uno viejo (porque el
// pedido cambió mientras tanto), se descarta.
let ultimoPedido = 0

async function cotizar() {
  const numero = ++ultimoPedido
  try {
    const resultado = await cotizarVenta(pedido.medio, pedido.itemsParaLaApi, pedido.descuento ?? 0)
    if (numero !== ultimoPedido) return
    cotizacion.value = resultado
    error.value = ''
  } catch (e) {
    if (numero !== ultimoPedido) return
    cotizacion.value = null
    error.value = e instanceof ErrorDeApi ? e.message : 'No se pudo calcular el total.'
  } finally {
    if (numero === ultimoPedido) calculando.value = false
  }
}

watch(
  () => [pedido.itemsParaLaApi, pedido.medio, pedido.descuento],
  () => {
    clearTimeout(temporizador)
    ultimoPedido++ // lo que estuviera en camino ya no sirve
    if (pedido.vacio || pedido.descuento === null) {
      // Sin nada que calcular (o con un descuento mal escrito, que se marca en su campo).
      cotizacion.value = null
      calculando.value = false
      error.value = ''
      return
    }
    calculando.value = true
    temporizador = setTimeout(cotizar, ESPERA_PARA_COTIZAR)
  },
  { deep: true, immediate: true },
)

onBeforeUnmount(() => clearTimeout(temporizador))
</script>

<template>
  <section class="pedido" aria-labelledby="titulo-del-pedido">
    <div class="pedido__encabezado">
      <h2 id="titulo-del-pedido" class="pedido__titulo">
        <template v-if="pedido.pedidoGuardado === null">Pedido</template>
        <template v-else>
          Pedido #{{ pedido.pedidoGuardado }}{{ pedido.cliente ? ` · ${pedido.cliente}` : '' }}
        </template>
      </h2>
      <button v-if="!pedido.vacio" type="button" class="pedido__vaciar" @click="pedido.vaciar()">
        Vaciar
      </button>
    </div>
    <p v-if="pedido.pedidoGuardado !== null" class="pedido__guardado">
      Pedido por cobrar: los cambios se guardan al cobrarlo o con "Guardar cambios".
      <button type="button" class="pedido__vaciar" @click="pedido.reiniciar()">
        Dejarlo para después
      </button>
    </p>

    <div class="medios" role="radiogroup" aria-label="Precios de">
      <button
        v-for="opcion in MEDIOS"
        :key="opcion.medio"
        type="button"
        role="radio"
        class="medios__opcion"
        :class="{ 'medios__opcion--elegida': pedido.medio === opcion.medio }"
        :aria-checked="pedido.medio === opcion.medio"
        @click="pedido.medio = opcion.medio"
      >
        {{ opcion.texto }}
      </button>
    </div>

    <p v-if="pedido.vacio" class="pedido__vacio">Tocá un producto para sumarlo.</p>

    <ul v-else class="lineas">
      <li v-for="(linea, indice) in pedido.lineas" :key="linea.clave" class="linea">
        <span class="linea__nombre">{{ nombreDeLinea(linea) }}</span>
        <div class="linea__cantidad">
          <button
            type="button"
            class="linea__boton"
            :aria-label="`Restar ${nombreDeLinea(linea)}`"
            @click="pedido.restar(linea.clave)"
          >
            −
          </button>
          <span class="linea__numero" aria-live="polite">{{ linea.cantidad }}</span>
          <button
            type="button"
            class="linea__boton"
            :aria-label="`Sumar ${nombreDeLinea(linea)}`"
            @click="pedido.sumarUno(linea.clave)"
          >
            +
          </button>
        </div>
        <span class="linea__importe">{{ importe(linea, indice) }}</span>
        <span v-if="seArman(linea)" class="linea__aviso">
          Sin stock: se {{ seArman(linea) === 1 ? 'arma' : 'arman' }} {{ seArman(linea) }} en el
          momento
        </span>
      </li>
    </ul>

    <BaseAviso v-if="error" tipo="error">{{ error }}</BaseAviso>

    <dl v-if="!pedido.vacio" class="totales" :class="{ 'totales--calculando': calculando }">
      <template v-if="cotizacion">
        <div class="totales__fila">
          <dt>Subtotal</dt>
          <dd>{{ formatearPrecio(cotizacion.subtotal) }}</dd>
        </div>
        <div
          v-for="promo in cotizacion.promos_aplicadas"
          :key="promo.promo_id"
          class="totales__fila totales__fila--promo"
        >
          <dt>{{ promo.nombre }}{{ promo.veces > 1 ? ` (×${promo.veces})` : '' }}</dt>
          <dd>− {{ formatearPrecio(promo.ahorro) }}</dd>
        </div>
        <div v-if="cotizacion.descuento" class="totales__fila">
          <dt>Descuento</dt>
          <dd>− {{ formatearPrecio(cotizacion.descuento) }}</dd>
        </div>
      </template>
      <div class="totales__fila totales__fila--total">
        <dt>Total</dt>
        <dd>
          <span v-if="calculando" role="status">Calculando…</span>
          <template v-else-if="cotizacion">{{ formatearPrecio(cotizacion.total) }}</template>
          <template v-else>—</template>
        </dd>
      </div>
    </dl>

    <CobroDelPedido
      v-if="!pedido.vacio"
      :cotizacion="cotizacion"
      :listo="!calculando && !error && cotizacion !== null"
      :hay-caja="props.hayCaja"
      @vendida="(venta, vuelto) => emit('vendida', venta, vuelto)"
      @guardado="(guardado) => emit('guardado', guardado)"
      @sin-caja="emit('sinCaja')"
    />
  </section>
</template>

<style scoped>
.pedido {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-4);
  padding: var(--espacio-4);
  background: var(--crema-claro);
  border-radius: var(--redondeo-grande);
  box-shadow: var(--sombra);
}

.pedido__encabezado {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.pedido__titulo {
  font-size: var(--tamano-grande);
}

.pedido__vaciar {
  padding: var(--espacio-1) var(--espacio-2);
  background: none;
  border: none;
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
  text-decoration: underline;
  cursor: pointer;
}

.pedido__guardado {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
}

.pedido__guardado .pedido__vaciar {
  padding: 0;
}

.pedido__vacio {
  color: var(--texto-suave);
}

.medios {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  padding: var(--espacio-1);
  background: var(--crema);
  border-radius: var(--redondeo);
}

.medios__opcion {
  min-height: 2.5rem;
  background: none;
  border: none;
  border-radius: calc(var(--redondeo) - 2px);
  color: var(--texto-suave);
  font-weight: 600;
  cursor: pointer;
}

.medios__opcion--elegida {
  background: var(--crema-claro);
  box-shadow: var(--sombra);
  color: var(--texto);
}

.lineas {
  display: flex;
  flex-direction: column;
  margin: 0;
  padding: 0;
  list-style: none;
}

.linea {
  display: grid;
  grid-template-columns: 1fr auto 5.5rem;
  align-items: center;
  gap: var(--espacio-2);
  padding: var(--espacio-2) 0;
}

.linea + .linea {
  border-top: 1px solid var(--crema-borde);
}

.linea__nombre {
  font-weight: 600;
  overflow-wrap: anywhere;
}

.linea__cantidad {
  display: flex;
  align-items: center;
  gap: var(--espacio-1);
}

.linea__boton {
  width: 2.25rem;
  height: 2.25rem;
  background: var(--crema);
  border: none;
  border-radius: var(--redondeo);
  font-size: 1.125rem;
  font-weight: 700;
  cursor: pointer;
}

.linea__boton:hover {
  background: var(--crema-borde);
}

.linea__aviso {
  grid-column: 1 / -1;
  justify-self: start;
  padding: 0 var(--espacio-2);
  background: var(--ambar-suave);
  border-radius: 999px;
  color: var(--ambar);
  font-size: var(--tamano-chico);
  font-weight: 600;
}

.linea__numero {
  min-width: 1.75rem;
  font-weight: 700;
  text-align: center;
  font-variant-numeric: tabular-nums;
}

.linea__importe {
  text-align: right;
  font-variant-numeric: tabular-nums;
}

.totales {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-1);
  margin: 0;
  padding-top: var(--espacio-3);
  border-top: 2px solid var(--crema-borde);
  transition: opacity 0.15s;
}

.totales--calculando {
  opacity: 0.6;
}

.totales__fila {
  display: flex;
  justify-content: space-between;
  gap: var(--espacio-3);
  font-variant-numeric: tabular-nums;
}

.totales__fila dd {
  margin: 0;
}

.totales__fila--promo {
  color: var(--verde);
}

.totales__fila--total {
  margin-top: var(--espacio-1);
  font-size: var(--tamano-grande);
  font-weight: 700;
}
</style>
