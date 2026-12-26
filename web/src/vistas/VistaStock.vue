<script setup lang="ts">
/*
  El stock de lo que lo lleva (empanadas, fatay y postres), por categoría.
  Lo que no queda o queda poco se marca. Lo ven los dos roles.
  "Cargar producción" pone un campo al lado de cada producto para anotar cuántas se
  cocinaron; se guarda todo junto (si algo está mal, no se guarda nada).
*/
import { computed, onMounted, ref } from 'vue'

import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseCampo from '@/componentes/BaseCampo.vue'
import { ErrorDeApi } from '@/servicios/api'
import { cargarProduccion, consultarStock, type StockDeProducto } from '@/servicios/stock'
import { agruparStock, leerProduccion, nivelDeStock } from '@/utilidades/stock'

const stock = ref<StockDeProducto[]>([])
const cargando = ref(true)
const error = ref('')
const busqueda = ref('')

const grupos = computed(() => agruparStock(stock.value, busqueda.value))

// La carga de producción: si está abierta y lo que se escribió en cada producto.
const cargandoProduccion = ref(false)
const escritas = ref<Record<number, string>>({})
const erroresDeProduccion = ref<Record<number, string>>({})
const guardando = ref(false)
const errorAlGuardar = ref('')
const exito = ref('')

const produccion = computed(() => leerProduccion(escritas.value))
const unidadesASumar = computed(() =>
  produccion.value.items.reduce((total, item) => total + item.cantidad, 0),
)

function empezarCarga() {
  escritas.value = {}
  erroresDeProduccion.value = {}
  errorAlGuardar.value = ''
  exito.value = ''
  cargandoProduccion.value = true
}

function cancelarCarga() {
  cargandoProduccion.value = false
}

async function guardarProduccion() {
  errorAlGuardar.value = ''
  const { items, errores } = produccion.value
  erroresDeProduccion.value = errores
  if (Object.keys(errores).length) return
  if (!items.length) {
    errorAlGuardar.value = 'Anotá cuántas se cocinaron de al menos un producto.'
    return
  }

  guardando.value = true
  try {
    stock.value = await cargarProduccion(items)
    const unidades = unidadesASumar.value
    exito.value = `Se ${unidades === 1 ? 'sumó 1 unidad' : `sumaron ${unidades} unidades`} al stock.`
    cargandoProduccion.value = false
  } catch (e) {
    errorAlGuardar.value = e instanceof ErrorDeApi ? e.message : 'No se pudo guardar la producción.'
  } finally {
    guardando.value = false
  }
}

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
    <div class="stock__encabezado">
      <h1 class="stock__titulo">Stock</h1>
      <BaseBoton v-if="!cargandoProduccion && !cargando && !error" @click="empezarCarga">
        Cargar producción
      </BaseBoton>
    </div>

    <BaseAviso v-if="exito" tipo="exito">{{ exito }}</BaseAviso>
    <BaseAviso v-if="cargandoProduccion" tipo="info">
      Anotá cuántas se cocinaron de cada producto (los que dejes vacíos no cambian).
    </BaseAviso>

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
            <label v-if="cargandoProduccion" class="fila__carga">
              <span aria-hidden="true">+</span>
              <input
                v-model="escritas[producto.producto_id]"
                class="fila__entrada"
                :class="{ 'fila__entrada--con-error': erroresDeProduccion[producto.producto_id] }"
                inputmode="numeric"
                autocomplete="off"
                :aria-label="`Cocinadas de ${producto.nombre}`"
                :aria-invalid="erroresDeProduccion[producto.producto_id] ? true : undefined"
              />
            </label>
            <p v-if="erroresDeProduccion[producto.producto_id]" class="fila__error">
              {{ erroresDeProduccion[producto.producto_id] }}
            </p>
          </li>
        </ul>
      </section>

      <form v-if="cargandoProduccion" class="carga" novalidate @submit.prevent="guardarProduccion">
        <BaseAviso v-if="errorAlGuardar" tipo="error">{{ errorAlGuardar }}</BaseAviso>
        <div class="carga__barra">
          <p class="carga__resumen" aria-live="polite">
            <template v-if="produccion.items.length">
              Vas a sumar <strong>{{ unidadesASumar }}</strong>
              {{ unidadesASumar === 1 ? 'unidad' : 'unidades' }} en
              {{ produccion.items.length }}
              {{ produccion.items.length === 1 ? 'producto' : 'productos' }}.
            </template>
            <template v-else>Todavía no anotaste nada.</template>
          </p>
          <div class="carga__acciones">
            <BaseBoton variante="secundario" @click="cancelarCarga">Cancelar</BaseBoton>
            <BaseBoton tipo="submit" :cargando="guardando">Guardar</BaseBoton>
          </div>
        </div>
      </form>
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

.stock__encabezado {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--espacio-3);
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
  flex-wrap: wrap;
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

.fila__carga {
  display: flex;
  align-items: center;
  gap: var(--espacio-1);
  color: var(--verde);
  font-weight: 700;
}

.fila__entrada {
  width: 4.5rem;
  min-height: 2.5rem;
  padding: 0 var(--espacio-2);
  background: var(--crema-claro);
  border: 2px solid var(--crema-borde);
  border-radius: var(--redondeo);
  text-align: right;
  font-variant-numeric: tabular-nums;
}

.fila__entrada:focus-visible {
  outline: none;
  border-color: var(--rojo-amorfi);
}

.fila__entrada--con-error {
  border-color: var(--rojo-fuerte);
}

.fila__error {
  flex-basis: 100%;
  color: var(--rojo-oscuro);
  font-size: var(--tamano-chico);
  text-align: right;
}

/*
  El resumen y los botones quedan fijos abajo mientras se completa la lista.
  En el celular, por encima del menú de abajo (--alto-del-menu lo define la plantilla).
*/
.carga {
  position: sticky;
  bottom: calc(var(--alto-del-menu, 0rem) + env(safe-area-inset-bottom) + var(--espacio-3));
  display: flex;
  flex-direction: column;
  gap: var(--espacio-2);
}

.carga__barra {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--espacio-3);
  padding: var(--espacio-3) var(--espacio-4);
  background: var(--crema-claro);
  border: 2px solid var(--crema-borde);
  border-radius: var(--redondeo-grande);
  box-shadow: var(--sombra);
}

.carga__acciones {
  display: flex;
  gap: var(--espacio-2);
}

@media (width >= 48rem) {
  .carga {
    bottom: var(--espacio-4);
  }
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
