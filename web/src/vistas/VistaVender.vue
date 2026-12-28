<script setup lang="ts">
/*
  La pantalla de vender. A la izquierda se eligen los productos y a la derecha queda el
  pedido con su total. Arriba, los pedidos guardados que faltan cobrar.
  Sin caja abierta no se cobra: muestra el formulario para abrirla, pero igual deja armar
  y guardar pedidos sin cobrar (ej.: los que llegan por WhatsApp antes de abrir).
  Al cobrar o guardar, avisa que salió bien y actualiza el stock y los pedidos por cobrar.
  Si se llega desde "Corregir" del historial, pone esa venta (ya anulada) en pantalla.
*/
import { computed, onMounted, ref } from 'vue'

import AperturaDeCaja from '@/componentes/AperturaDeCaja.vue'
import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import ElegirProductos from '@/componentes/ElegirProductos.vue'
import PedidoActual from '@/componentes/PedidoActual.vue'
import PedidosPorCobrar from '@/componentes/PedidosPorCobrar.vue'
import { useImpresion } from '@/almacenes/impresion'
import { usePedido } from '@/almacenes/pedido'
import { ErrorDeApi } from '@/servicios/api'
import { consultarCajaAbierta, type Caja } from '@/servicios/caja'
import { listarProductos, listarPromos, type Producto, type Promo } from '@/servicios/catalogo'
import { consultarStock, type StockDeProducto } from '@/servicios/stock'
import { listarPedidosPendientes, type Pedido } from '@/servicios/pedidos'
import type { Venta } from '@/servicios/ventas'
import { comandaDePedido, comandaDeVenta } from '@/utilidades/comanda'
import { formatearHora, formatearPrecio } from '@/utilidades/formato'

const caja = ref<Caja | null>(null)
const productos = ref<Producto[]>([])
const stockActual = ref<StockDeProducto[]>([])
const pendientes = ref<Pedido[]>([])
const promos = ref<Promo[]>([])
const cargando = ref(true)
const error = ref('')
// La última venta registrada, para avisar que salió bien (hasta la siguiente).
const ultimaVenta = ref<Venta | null>(null)
// El vuelto de esa venta, si se escribió con cuánto pagó (para tenerlo a mano al dar el cambio).
const ultimoVuelto = ref<number | null>(null)
// El último pedido guardado sin cobrar, para avisar que quedó anotado (hasta lo siguiente).
const ultimoPedido = ref<Pedido | null>(null)
// Al abrir un pedido con productos que ya no están en la carta: cuántos ítems quedaron afuera.
const itemsAfuera = ref(0)

const pedido = usePedido()
const impresion = useImpresion()
// La venta que se está corrigiendo (ya anulada), para recordarlo hasta cobrarla de nuevo.
const corrigiendo = ref<Venta | null>(null)

// El administrador recibe también los desactivados: esos no se venden.
const activos = computed(() => productos.value.filter((p) => p.activo))
const stock = computed(() => new Map(stockActual.value.map((s) => [s.producto_id, s.cantidad])))

/** Los productos, las promos, el stock y los pedidos por cobrar (se piden juntos). */
async function cargarProductos() {
  ;[productos.value, promos.value, stockActual.value, pendientes.value] = await Promise.all([
    listarProductos(),
    listarPromos(),
    consultarStock(),
    listarPedidosPendientes(),
  ])
}

async function intentar(accion: () => Promise<void>) {
  cargando.value = true
  error.value = ''
  try {
    await accion()
  } catch (e) {
    error.value = e instanceof ErrorDeApi ? e.message : 'No se pudo cargar la pantalla.'
  } finally {
    cargando.value = false
  }
}

/** La caja (o que no hay), los productos, el stock y los pedidos por cobrar. */
function cargar() {
  return intentar(async () => {
    ;[caja.value] = await Promise.all([consultarCajaAbierta(), cargarProductos()])
    ponerLaVentaACorregir()
  })
}

/** Si se llegó desde "Corregir", pone esa venta en pantalla (con la carta ya cargada). */
function ponerLaVentaACorregir() {
  const venta = pedido.ventaACorregir
  if (!venta) return
  pedido.ventaACorregir = null
  corrigiendo.value = venta
  itemsAfuera.value = pedido.cargarVenta(venta, activos.value)
}

function alAbrirLaCaja(abierta: Caja) {
  caja.value = abierta
}

/** Después de vender, guardar o cancelar: el stock y los pedidos por cobrar cambiaron. */
async function actualizarStock() {
  itemsAfuera.value = 0
  corrigiendo.value = null
  try {
    ;[stockActual.value, pendientes.value] = await Promise.all([
      consultarStock(),
      listarPedidosPendientes(),
    ])
  } catch {
    // Lo vendido o guardado ya quedó: si falla, se actualiza la próxima vez que se cargue.
  }
}

function alVender(venta: Venta, vuelto: number | null) {
  ultimaVenta.value = venta
  ultimoVuelto.value = vuelto
  ultimoPedido.value = null
  return actualizarStock()
}

function alGuardar(guardado: Pedido) {
  ultimoPedido.value = guardado
  ultimaVenta.value = null
  return actualizarStock()
}

/** Pone el pedido guardado en pantalla, para agregarle cosas o cobrarlo. */
function alAbrirUnPedido(guardado: Pedido) {
  ultimaVenta.value = null
  ultimoPedido.value = null
  corrigiendo.value = null
  itemsAfuera.value = pedido.cargarPedido(guardado, activos.value)
}

function alCancelarUnPedido(cancelado: Pedido) {
  if (pedido.pedidoGuardado === cancelado.id) pedido.reiniciar()
  ultimoPedido.value = null
  return actualizarStock()
}

/** La caja se cerró mientras se armaba el pedido: hay que volver a abrirla. */
function alPerderLaCaja() {
  caja.value = null
}

onMounted(cargar)
</script>

<template>
  <div class="vender">
    <h1 class="vender__titulo">Vender</h1>

    <p v-if="cargando" class="vender__estado" role="status">Cargando…</p>

    <div v-else-if="error" class="vender__error">
      <BaseAviso tipo="error">{{ error }}</BaseAviso>
      <BaseBoton variante="secundario" @click="cargar">Reintentar</BaseBoton>
    </div>

    <template v-else>
      <AperturaDeCaja v-if="!caja" @abierta="alAbrirLaCaja" />
      <BaseAviso v-if="ultimaVenta" tipo="exito">
        Venta registrada: {{ formatearPrecio(ultimaVenta.total)
        }}{{ ultimaVenta.cliente ? ` · ${ultimaVenta.cliente}` : '' }}
        <template v-if="ultimoVuelto">
          · Vuelto: <strong>{{ formatearPrecio(ultimoVuelto) }}</strong>
        </template>
        <button
          type="button"
          class="vender__imprimir"
          @click="impresion.imprimirComanda(comandaDeVenta(ultimaVenta, productos))"
        >
          Imprimir comanda
        </button>
      </BaseAviso>
      <BaseAviso v-if="ultimoPedido" tipo="exito">
        Pedido #{{ ultimoPedido.id }} guardado sin cobrar{{
          ultimoPedido.cliente ? ` · ${ultimoPedido.cliente}` : ''
        }}
        <button
          type="button"
          class="vender__imprimir"
          @click="impresion.imprimirComanda(comandaDePedido(ultimoPedido, productos))"
        >
          Imprimir comanda
        </button>
      </BaseAviso>
      <BaseAviso v-if="corrigiendo" tipo="info">
        Corrigiendo la venta de las {{ formatearHora(corrigiendo.creada_en) }} ({{
          formatearPrecio(corrigiendo.total)
        }}): ya quedó anulada. Cambiá lo que haga falta y cobrala de nuevo.
      </BaseAviso>
      <BaseAviso v-if="itemsAfuera" tipo="error">
        {{ itemsAfuera === 1 ? 'Un ítem quedó afuera' : `${itemsAfuera} ítems quedaron afuera` }}
        del pedido: esos productos ya no están en la carta. Al guardar o cobrar, no se incluyen.
      </BaseAviso>
      <PedidosPorCobrar
        :pedidos="pendientes"
        :carta="productos"
        @abrir="alAbrirUnPedido"
        @cancelado="alCancelarUnPedido"
      />
      <div class="vender__columnas">
        <ElegirProductos :productos="activos" :stock="stock" :promos="promos" />
        <PedidoActual
          class="vender__pedido"
          :stock="stock"
          :hay-caja="caja !== null"
          @vendida="alVender"
          @guardado="alGuardar"
          @sin-caja="alPerderLaCaja"
        />
      </div>
    </template>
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

.vender__imprimir {
  margin-left: var(--espacio-2);
  padding: var(--espacio-1) var(--espacio-3);
  border: 2px solid currentcolor;
  border-radius: var(--redondeo);
  background: none;
  color: inherit;
  font-weight: 600;
  cursor: pointer;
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

.vender__columnas {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-5);
}

/* Computadora: los productos a la izquierda y el pedido fijo a la derecha, siempre a la vista. */
@media (width >= 64rem) {
  .vender__columnas {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 22rem;
    align-items: start;
  }

  /* 5rem: lo que ocupa el encabezado de la app, que también queda fijo arriba. */
  .vender__pedido {
    position: sticky;
    top: 5rem;
    max-height: calc(100dvh - 6rem);
    overflow-y: auto;
  }
}
</style>
