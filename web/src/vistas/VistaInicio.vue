<script setup lang="ts">
/*
  Pantalla de inicio: el resumen del día. Si la caja está abierta y cuánto se vendió,
  qué productos están sin stock o con poco, cuántos pedidos faltan cobrar y accesos
  directos a lo que más se usa. Cada cosa se pide por separado: si una falla, lo demás
  se muestra igual.
*/
import { computed, onMounted, ref } from 'vue'
import { RouterLink } from 'vue-router'

import BaseTarjeta from '@/componentes/BaseTarjeta.vue'
import { useSesion } from '@/almacenes/sesion'
import { consultarCajaAbierta, type Caja } from '@/servicios/caja'
import { listarPedidosPendientes } from '@/servicios/pedidos'
import { consultarStock, type StockDeProducto } from '@/servicios/stock'
import { formatearHora, formatearPrecio } from '@/utilidades/formato'
import { nivelDeStock } from '@/utilidades/stock'

const sesion = useSesion()

const caja = ref<Caja | null>(null)
const cargandoCaja = ref(true)
const errorDeCaja = ref(false)

const stock = ref<StockDeProducto[]>([])
const cargandoStock = ref(true)
const errorDeStock = ref(false)

// Cuántos pedidos faltan cobrar (0 también si no se pudo saber: es solo un recordatorio).
const pedidosSinCobrar = ref(0)

/** Los que están sin stock o con poco: primero los que no tienen, después por nombre. */
const conPocoStock = computed(() =>
  stock.value
    .map((producto) => ({
      ...producto,
      nivel: nivelDeStock(producto.categoria, producto.cantidad),
    }))
    .filter((producto) => producto.nivel !== 'bien')
    .sort(
      (a, b) =>
        Number(a.nivel === 'poco') - Number(b.nivel === 'poco') ||
        a.nombre.localeCompare(b.nombre, 'es'),
    ),
)

async function cargarCaja() {
  try {
    caja.value = await consultarCajaAbierta()
  } catch {
    errorDeCaja.value = true
  } finally {
    cargandoCaja.value = false
  }
}

async function cargarStock() {
  try {
    stock.value = await consultarStock()
  } catch {
    errorDeStock.value = true
  } finally {
    cargandoStock.value = false
  }
}

async function contarPedidosSinCobrar() {
  try {
    pedidosSinCobrar.value = (await listarPedidosPendientes()).length
  } catch {
    pedidosSinCobrar.value = 0
  }
}

onMounted(() => Promise.all([cargarCaja(), cargarStock(), contarPedidosSinCobrar()]))
</script>

<template>
  <div class="inicio">
    <h1 class="inicio__titulo">Hola, {{ sesion.usuario?.nombre }}</h1>

    <nav class="accesos" aria-label="Accesos directos">
      <RouterLink :to="{ name: 'vender' }" class="acceso acceso--principal">Vender</RouterLink>
      <RouterLink :to="{ name: 'caja' }" class="acceso">Caja</RouterLink>
      <RouterLink :to="{ name: 'stock' }" class="acceso">Stock</RouterLink>
    </nav>

    <RouterLink v-if="pedidosSinCobrar" :to="{ name: 'vender' }" class="por-cobrar">
      {{
        pedidosSinCobrar === 1
          ? 'Hay 1 pedido por cobrar'
          : `Hay ${pedidosSinCobrar} pedidos por cobrar`
      }}
      <span aria-hidden="true">→</span>
    </RouterLink>

    <BaseTarjeta titulo="Caja">
      <p v-if="cargandoCaja" class="inicio__nota" role="status">Cargando…</p>
      <p v-else-if="errorDeCaja" class="inicio__nota">No se pudo cargar la caja.</p>
      <p v-else-if="!caja" class="inicio__nota">
        No hay caja abierta. Para vender, primero hay que abrirla.
      </p>
      <template v-else>
        <p class="inicio__nota">Abierta desde las {{ formatearHora(caja.abierta_en) }}</p>
        <dl class="numeros">
          <div class="numero">
            <dt>Vendido</dt>
            <dd class="numero__grande">{{ formatearPrecio(caja.total_vendido) }}</dd>
          </div>
          <div class="numero">
            <dt>Ventas</dt>
            <dd class="numero__grande">{{ caja.cantidad_de_ventas }}</dd>
          </div>
          <div class="numero">
            <dt>Efectivo</dt>
            <dd>{{ formatearPrecio(caja.efectivo_esperado) }}</dd>
          </div>
          <div class="numero">
            <dt>Mercado Pago</dt>
            <dd>{{ formatearPrecio(caja.transferencia_esperada) }}</dd>
          </div>
        </dl>
      </template>
    </BaseTarjeta>

    <BaseTarjeta titulo="Stock">
      <p v-if="cargandoStock" class="inicio__nota" role="status">Cargando…</p>
      <p v-else-if="errorDeStock" class="inicio__nota">No se pudo cargar el stock.</p>
      <p v-else-if="conPocoStock.length === 0" class="inicio__nota">Todo con stock.</p>
      <ul v-else class="faltantes">
        <li
          v-for="producto in conPocoStock"
          :key="producto.producto_id"
          class="faltante"
          :class="`faltante--${producto.nivel}`"
        >
          <span>{{ producto.nombre }}</span>
          <span class="faltante__cantidad">
            {{ producto.nivel === 'sin' ? 'Sin stock' : `Quedan ${producto.cantidad}` }}
          </span>
        </li>
      </ul>
    </BaseTarjeta>
  </div>
</template>

<style scoped>
.inicio {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-5);
  max-width: 40rem;
}

.inicio__titulo {
  font-size: var(--tamano-titulo);
}

.accesos {
  display: flex;
  flex-wrap: wrap;
  gap: var(--espacio-3);
}

.acceso {
  display: inline-flex;
  flex: 1 1 8rem;
  align-items: center;
  justify-content: center;
  min-height: var(--alto-tocable);
  padding: 0 var(--espacio-4);
  border: 2px solid var(--crema-borde);
  border-radius: var(--redondeo);
  background: var(--crema-claro);
  color: var(--texto);
  font-weight: 600;
  text-decoration: none;
  transition: background var(--transicion);
}

.acceso:hover {
  background: var(--crema);
}

.acceso--principal {
  border-color: var(--rojo-amorfi);
  background: var(--rojo-amorfi);
  color: white;
}

.acceso--principal:hover {
  background: var(--rojo-fuerte);
}

.por-cobrar {
  display: flex;
  justify-content: space-between;
  padding: var(--espacio-3) var(--espacio-4);
  border-radius: var(--redondeo);
  background: var(--crema);
  color: var(--texto);
  font-weight: 600;
  text-decoration: none;
}

.por-cobrar:hover {
  background: var(--crema-borde);
}

.inicio__nota {
  color: var(--texto-suave);
}

.numeros {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: var(--espacio-3);
}

.numero dt {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
}

.numero dd {
  font-variant-numeric: tabular-nums;
  font-weight: 600;
}

.numero__grande {
  font-size: var(--tamano-grande);
}

.faltantes {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-1);
  padding: 0;
  list-style: none;
}

.faltante {
  display: flex;
  justify-content: space-between;
  gap: var(--espacio-3);
}

.faltante__cantidad {
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.faltante--poco .faltante__cantidad {
  color: var(--ambar);
}

.faltante--sin .faltante__cantidad {
  color: var(--rojo-oscuro);
}
</style>
