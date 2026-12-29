<script setup lang="ts">
/*
  La carta: los productos por categoría y las promos, con sus precios.
  Los dos roles la ven; el administrador ve también lo desactivado (en gris).
*/
import { computed, onMounted, ref } from 'vue'

import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseCampo from '@/componentes/BaseCampo.vue'
import FormularioPreciosDeCategoria from '@/componentes/FormularioPreciosDeCategoria.vue'
import FormularioProducto from '@/componentes/FormularioProducto.vue'
import FormularioPromo from '@/componentes/FormularioPromo.vue'
import FormularioPromoNueva from '@/componentes/FormularioPromoNueva.vue'
import PreciosDeLaCarta from '@/componentes/PreciosDeLaCarta.vue'
import { useSesion } from '@/almacenes/sesion'
import { ErrorDeApi } from '@/servicios/api'
import {
  listarProductos,
  listarPromos,
  type Categoria,
  type Producto,
  type Promo,
} from '@/servicios/catalogo'
import {
  agruparProductos,
  CATEGORIAS,
  CATEGORIAS_CON_PRECIO_COMUN,
  filtrarPromos,
} from '@/utilidades/carta'

const productos = ref<Producto[]>([])
const promos = ref<Promo[]>([])
const cargando = ref(true)
const error = ref('')
const busqueda = ref('')

const sesion = useSesion()
// La ventana del formulario: cerrada, para un producto nuevo, o para editar uno.
const formulario = ref<{ producto?: Producto } | null>(null)

/** Al guardar, la carta se actualiza sin volver a pedirla. */
function alGuardar(guardado: Producto) {
  const indice = productos.value.findIndex((p) => p.id === guardado.id)
  if (indice === -1) productos.value.push(guardado)
  else productos.value[indice] = guardado
  formulario.value = null
}

// La promo que se está editando (o null si la ventana está cerrada).
const promoEditada = ref<Promo | null>(null)

function alGuardarPromo(guardada: Promo) {
  const indice = promos.value.findIndex((p) => p.id === guardada.id)
  if (indice !== -1) promos.value[indice] = guardada
  promoEditada.value = null
}

// La ventana para crear una promo.
const creandoPromo = ref(false)

function alCrearPromo(creada: Promo) {
  promos.value.push(creada)
  creandoPromo.value = false
}

// La ventana para cambiar los precios de una categoría entera (o null si está cerrada).
const preciosDe = ref<Categoria | null>(null)
const nombreDe = (categoria: Categoria) =>
  CATEGORIAS.find((c) => c.categoria === categoria)?.nombre ?? categoria

/** La API cambió los activos de la categoría: se cambian igual acá, sin volver a pedir. */
function alCambiarPrecios(categoria: Categoria, efectivo: number, transferencia: number) {
  for (const producto of productos.value) {
    if (producto.categoria === categoria && producto.activo) {
      producto.precio_efectivo = efectivo
      producto.precio_transferencia = transferencia
    }
  }
  preciosDe.value = null
}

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
    <div class="carta__encabezado">
      <h1 class="carta__titulo">Carta</h1>
      <div v-if="sesion.esAdministrador" class="carta__acciones">
        <!-- La promo se arma con los productos de la carta: hacen falta ya cargados. -->
        <BaseBoton
          variante="secundario"
          :deshabilitado="cargando || !!error"
          @click="creandoPromo = true"
        >
          Nueva promo
        </BaseBoton>
        <BaseBoton @click="formulario = {}">Nuevo producto</BaseBoton>
      </div>
    </div>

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
        <div class="carta__encabezado-grupo">
          <h2 class="carta__subtitulo">{{ grupo.nombre }}</h2>
          <button
            v-if="sesion.esAdministrador && CATEGORIAS_CON_PRECIO_COMUN.includes(grupo.categoria)"
            type="button"
            class="item__editar"
            @click="preciosDe = grupo.categoria"
          >
            Cambiar precios
          </button>
        </div>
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
            <button
              v-if="sesion.esAdministrador"
              type="button"
              class="item__editar"
              :aria-label="`Editar ${producto.nombre}`"
              @click="formulario = { producto }"
            >
              Editar
            </button>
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
            <button
              v-if="sesion.esAdministrador"
              type="button"
              class="item__editar"
              :aria-label="`Editar ${promo.nombre}`"
              @click="promoEditada = promo"
            >
              Editar
            </button>
          </li>
        </ul>
      </section>
    </template>

    <FormularioProducto
      v-if="formulario"
      :producto="formulario.producto"
      @guardado="alGuardar"
      @cerrar="formulario = null"
    />

    <FormularioPromo
      v-if="promoEditada"
      :promo="promoEditada"
      @guardado="alGuardarPromo"
      @cerrar="promoEditada = null"
    />

    <FormularioPromoNueva
      v-if="creandoPromo"
      :productos="productos"
      @guardado="alCrearPromo"
      @cerrar="creandoPromo = false"
    />

    <FormularioPreciosDeCategoria
      v-if="preciosDe"
      :categoria="preciosDe"
      :nombre="nombreDe(preciosDe)"
      :productos="productos.filter((p) => p.categoria === preciosDe)"
      @guardado="(efectivo, transferencia) => alCambiarPrecios(preciosDe!, efectivo, transferencia)"
      @cerrar="preciosDe = null"
    />
  </div>
</template>

<style scoped>
.carta {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-5);
  max-width: 48rem;
}

.carta__encabezado {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--espacio-3);
}

.carta__acciones {
  display: flex;
  flex-wrap: wrap;
  gap: var(--espacio-3);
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

.carta__encabezado-grupo {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--espacio-3);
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

.item--desactivado .item__texto,
.item--desactivado .precios {
  opacity: 0.55;
}

.item__editar {
  min-height: 2.75rem;
  padding: 0 var(--espacio-3);
  background: none;
  border: 2px solid var(--crema-borde);
  border-radius: var(--redondeo);
  font-size: var(--tamano-chico);
  font-weight: 600;
  cursor: pointer;
}

.item__editar:hover {
  border-color: var(--texto-suave);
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
