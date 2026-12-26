<script setup lang="ts">
/*
  La carta: los productos por categoría y las promos, con sus precios.
  Los dos roles la ven; el administrador ve también lo desactivado (en gris).
*/
import { computed, onMounted, ref } from 'vue'

import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseCampo from '@/componentes/BaseCampo.vue'
import PreciosDeLaCarta from '@/componentes/PreciosDeLaCarta.vue'
import { ErrorDeApi } from '@/servicios/api'
import { listarProductos, listarPromos, type Producto, type Promo } from '@/servicios/catalogo'
import { agruparProductos, filtrarPromos } from '@/utilidades/carta'

const productos = ref<Producto[]>([])
const promos = ref<Promo[]>([])
const cargando = ref(true)
const error = ref('')
const busqueda = ref('')

const grupos = computed(() => agruparProductos(productos.value, busqueda.value))
const promosVisibles = computed(() => filtrarPromos(promos.value, busqueda.value))
const sinResultados = computed(
  () => !cargando.value && grupos.value.length === 0 && promosVisibles.value.length === 0,
)

async function cargar() {
  cargando.value = true
  error.value = ''
  try {
    // Los dos pedidos a la vez: la carta aparece cuando llegan ambos.
    ;[productos.value, promos.value] = await Promise.all([listarProductos(), listarPromos()])
  } catch (e) {
    error.value = e instanceof ErrorDeApi ? e.message : 'No se pudo cargar la carta.'
  } finally {
    cargando.value = false
  }
}

onMounted(cargar)
</script>

<template>
  <div class="carta">
    <h1 class="carta__titulo">Carta</h1>

    <BaseCampo v-model="busqueda" etiqueta="Buscar" tipo="search" />

    <p v-if="cargando" class="carta__estado" role="status">Cargando la carta…</p>

    <div v-else-if="error" class="carta__error">
      <BaseAviso tipo="error">{{ error }}</BaseAviso>
      <BaseBoton variante="secundario" @click="cargar">Reintentar</BaseBoton>
    </div>

    <template v-else>
      <p v-if="sinResultados" class="carta__estado">
        No hay nada que coincida con “{{ busqueda }}”.
      </p>

      <section v-for="grupo in grupos" :key="grupo.categoria" class="carta__grupo">
        <h2 class="carta__subtitulo">{{ grupo.nombre }}</h2>
        <ul class="carta__lista">
          <li
            v-for="producto in grupo.productos"
            :key="producto.id"
            class="item"
            :class="{ 'item--desactivado': !producto.activo }"
          >
            <div class="item__texto">
              <span class="item__nombre">
                {{ producto.nombre }}
                <span v-if="!producto.activo" class="item__etiqueta">Desactivado</span>
              </span>
              <span v-if="producto.descripcion" class="item__descripcion">
                {{ producto.descripcion }}
              </span>
            </div>
            <PreciosDeLaCarta
              :efectivo="producto.precio_efectivo"
              :transferencia="producto.precio_transferencia"
            />
          </li>
        </ul>
      </section>

      <section v-if="promosVisibles.length" class="carta__grupo">
        <h2 class="carta__subtitulo">Promos</h2>
        <ul class="carta__lista">
          <li
            v-for="promo in promosVisibles"
            :key="promo.id"
            class="item"
            :class="{ 'item--desactivado': !promo.activo }"
          >
            <div class="item__texto">
              <span class="item__nombre">
                {{ promo.nombre }}
                <span v-if="!promo.activo" class="item__etiqueta">Desactivada</span>
              </span>
              <span class="item__descripcion">{{ promo.descripcion }}</span>
            </div>
            <PreciosDeLaCarta
              :efectivo="promo.precio_efectivo"
              :transferencia="promo.precio_transferencia"
            />
          </li>
        </ul>
      </section>
    </template>
  </div>
</template>

<style scoped>
.carta {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-5);
  max-width: 48rem;
}

.carta__titulo {
  font-size: var(--tamano-titulo);
}

.carta__estado {
  color: var(--texto-suave);
}

.carta__error {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--espacio-3);
}

.carta__grupo {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-2);
}

.carta__subtitulo {
  color: var(--rojo-fuerte);
  font-size: var(--tamano-grande);
}

.carta__lista {
  margin: 0;
  padding: 0;
  overflow: hidden;
  background: var(--crema-claro);
  border-radius: var(--redondeo-grande);
  box-shadow: var(--sombra);
  list-style: none;
}

.item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--espacio-4);
  padding: var(--espacio-3) var(--espacio-4);
}

.item + .item {
  border-top: 1px solid var(--crema-borde);
}

.item__texto {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.item__nombre {
  font-weight: 600;
}

.item__descripcion {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
}

.item--desactivado {
  opacity: 0.55;
}

.item__etiqueta {
  margin-left: var(--espacio-2);
  padding: 0 var(--espacio-2);
  background: var(--crema-borde);
  border-radius: 999px;
  font-size: 0.75rem;
  font-weight: 600;
  vertical-align: middle;
}
</style>
