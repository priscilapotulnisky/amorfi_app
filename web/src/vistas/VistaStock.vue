<script setup lang="ts">
/*
  El stock de lo que lo lleva (empanadas, fatay y postres), por categoría.
  Lo que no queda o queda poco se marca. Lo ven los dos roles.
  (Cargar la producción se suma en el próximo paso.)
*/
import { computed, onMounted, ref } from 'vue'

import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseCampo from '@/componentes/BaseCampo.vue'
import { ErrorDeApi } from '@/servicios/api'
import { consultarStock, type StockDeProducto } from '@/servicios/stock'
import { agruparStock, nivelDeStock } from '@/utilidades/stock'

const stock = ref<StockDeProducto[]>([])
const cargando = ref(true)
const error = ref('')
const busqueda = ref('')

const grupos = computed(() => agruparStock(stock.value, busqueda.value))

const TEXTO_DEL_NIVEL = { sin: 'Sin stock', poco: 'Queda poco', bien: '' } as const

async function cargar() {
  cargando.value = true
  error.value = ''
  try {
    stock.value = await consultarStock()
  } catch (e) {
    error.value = e instanceof ErrorDeApi ? e.message : 'No se pudo cargar el stock.'
  } finally {
    cargando.value = false
  }
}

onMounted(cargar)
</script>

<template>
  <div class="stock">
    <h1 class="stock__titulo">Stock</h1>

    <BaseCampo v-model="busqueda" etiqueta="Buscar" tipo="search" />

    <p v-if="cargando" class="stock__estado" role="status">Cargando el stock…</p>

    <div v-else-if="error" class="stock__error">
      <BaseAviso tipo="error">{{ error }}</BaseAviso>
      <BaseBoton variante="secundario" @click="cargar">Reintentar</BaseBoton>
    </div>

    <template v-else>
      <p v-if="!grupos.length" class="stock__estado">
        {{
          busqueda ? `No hay nada que coincida con “${busqueda}”.` : 'No hay productos con stock.'
        }}
      </p>

      <section v-for="grupo in grupos" :key="grupo.categoria" class="stock__grupo">
        <h2 class="stock__subtitulo">{{ grupo.nombre }}</h2>
        <ul class="stock__lista">
          <li
            v-for="producto in grupo.productos"
            :key="producto.producto_id"
            class="fila"
            :class="`fila--${nivelDeStock(producto.categoria, producto.cantidad)}`"
          >
            <span class="fila__nombre">{{ producto.nombre }}</span>
            <span
              v-if="nivelDeStock(producto.categoria, producto.cantidad) !== 'bien'"
              class="fila__etiqueta"
            >
              {{ TEXTO_DEL_NIVEL[nivelDeStock(producto.categoria, producto.cantidad)] }}
            </span>
            <span class="fila__cantidad">{{ producto.cantidad }}</span>
          </li>
        </ul>
      </section>
    </template>
  </div>
</template>

<style scoped>
.stock {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-5);
  max-width: 40rem;
}

.stock__titulo {
  font-size: var(--tamano-titulo);
}

.stock__estado {
  color: var(--texto-suave);
}

.stock__error {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--espacio-3);
}

.stock__grupo {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-2);
}

.stock__subtitulo {
  color: var(--rojo-fuerte);
  font-size: var(--tamano-grande);
}

.stock__lista {
  margin: 0;
  padding: 0;
  overflow: hidden;
  background: var(--crema-claro);
  border-radius: var(--redondeo-grande);
  box-shadow: var(--sombra);
  list-style: none;
}

.fila {
  display: flex;
  align-items: center;
  gap: var(--espacio-3);
  padding: var(--espacio-3) var(--espacio-4);
}

.fila + .fila {
  border-top: 1px solid var(--crema-borde);
}

.fila__nombre {
  flex: 1;
  font-weight: 600;
}

.fila__etiqueta {
  padding: 0 var(--espacio-2);
  border-radius: 999px;
  font-size: 0.75rem;
  font-weight: 600;
}

.fila__cantidad {
  min-width: 3rem;
  font-size: var(--tamano-grande);
  font-weight: 700;
  text-align: right;
  font-variant-numeric: tabular-nums;
}

.fila--poco .fila__etiqueta {
  background: var(--ambar-suave);
  color: var(--ambar);
}

.fila--poco .fila__cantidad {
  color: var(--ambar);
}

.fila--sin .fila__etiqueta {
  background: var(--rojo-suave);
  color: var(--rojo-oscuro);
}

.fila--sin .fila__cantidad {
  color: var(--rojo-oscuro);
}
</style>
