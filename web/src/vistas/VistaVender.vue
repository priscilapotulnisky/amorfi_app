<script setup lang="ts">
/*
  La pantalla de vender. Primero se fija si hay una caja abierta: sin caja no se vende,
  así que si no hay, muestra el formulario para abrirla. Con la caja abierta, a la
  izquierda se eligen los productos y a la derecha queda el pedido con su total.
  (El miti miti, los ítems libres y el cobro se suman en los próximos pasos.)
*/
import { computed, onMounted, ref } from 'vue'

import AperturaDeCaja from '@/componentes/AperturaDeCaja.vue'
import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import ElegirProductos from '@/componentes/ElegirProductos.vue'
import PedidoActual from '@/componentes/PedidoActual.vue'
import { ErrorDeApi } from '@/servicios/api'
import { consultarCajaAbierta, type Caja } from '@/servicios/caja'
import { listarProductos, type Producto } from '@/servicios/catalogo'
import { consultarStock, type StockDeProducto } from '@/servicios/stock'

const caja = ref<Caja | null>(null)
const productos = ref<Producto[]>([])
const stockActual = ref<StockDeProducto[]>([])
const cargando = ref(true)
const error = ref('')

// El administrador recibe también los desactivados: esos no se venden.
const activos = computed(() => productos.value.filter((p) => p.activo))
const stock = computed(() => new Map(stockActual.value.map((s) => [s.producto_id, s.cantidad])))

/** Los productos y el stock (se piden juntos). */
async function cargarProductos() {
  ;[productos.value, stockActual.value] = await Promise.all([listarProductos(), consultarStock()])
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

/** Primero la caja; si está abierta, también los productos. */
function cargar() {
  return intentar(async () => {
    caja.value = await consultarCajaAbierta()
    if (caja.value) await cargarProductos()
  })
}

function alAbrirLaCaja(abierta: Caja) {
  caja.value = abierta
  return intentar(cargarProductos)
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

    <AperturaDeCaja v-else-if="!caja" @abierta="alAbrirLaCaja" />

    <div v-else class="vender__columnas">
      <ElegirProductos :productos="activos" :stock="stock" />
      <PedidoActual class="vender__pedido" :stock="stock" />
    </div>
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
