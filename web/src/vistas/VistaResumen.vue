<script setup lang="ts">
/*
  Resumen por producto (solo el administrador): cuánto se vendió de cada producto entre
  dos días, de más a menos, con las unidades y la plata. Sin las ventas anuladas.
  Las pizzas van separadas por forma (piedra o molde). El miti miti cuenta media pizza
  de cada gusto. Por defecto: lo que va del mes.
*/
import { computed, onMounted, ref, watch } from 'vue'

import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseCampo from '@/componentes/BaseCampo.vue'
import BaseSelector from '@/componentes/BaseSelector.vue'
import { ErrorDeApi } from '@/servicios/api'
import { resumenPorProducto, type LineaDeResumen } from '@/servicios/resumen'
import { CATEGORIAS, nombreConForma } from '@/utilidades/carta'
import { formatearPrecio } from '@/utilidades/formato'
import { formatearUnidades, hoyEnArgentina, primerDiaDelMes } from '@/utilidades/historial'

const hoy = hoyEnArgentina()
const desde = ref(primerDiaDelMes(hoy))
const hasta = ref(hoy)
const categoria = ref('todas')

const lineas = ref<LineaDeResumen[]>([])
const cargando = ref(true)
const error = ref('')

// "libres": los ítems libres (no tienen categoría).
const OPCIONES = [
  { valor: 'todas', texto: 'Todas' },
  ...CATEGORIAS.map((c) => ({ valor: c.categoria, texto: c.nombre })),
  { valor: 'libres', texto: 'Ítems libres' },
]

const visibles = computed(() =>
  lineas.value.filter((linea) => {
    if (categoria.value === 'todas') return true
    if (categoria.value === 'libres') return linea.categoria === null
    return linea.categoria === categoria.value
  }),
)
const totalUnidades = computed(() => visibles.value.reduce((suma, l) => suma + l.unidades, 0))
const totalImporte = computed(() => visibles.value.reduce((suma, l) => suma + l.importe, 0))

const rangoInvalido = computed(() => !desde.value || !hasta.value || desde.value > hasta.value)

// Si se cambian las fechas antes de que llegue la respuesta anterior, esa se descarta.
let ultimaCarga = 0

async function cargar() {
  if (rangoInvalido.value) return
  const carga = ++ultimaCarga
  cargando.value = true
  error.value = ''
  try {
    const resultado = await resumenPorProducto(desde.value, hasta.value)
    if (carga === ultimaCarga) lineas.value = resultado
  } catch (e) {
    if (carga === ultimaCarga)
      error.value = e instanceof ErrorDeApi ? e.message : 'No se pudo cargar el resumen.'
  } finally {
    if (carga === ultimaCarga) cargando.value = false
  }
}

watch([desde, hasta], cargar)
onMounted(cargar)
</script>

<template>
  <div class="resumen">
    <h1 class="resumen__titulo">Resumen por producto</h1>

    <div class="resumen__filtros">
      <BaseCampo v-model="desde" etiqueta="Desde" tipo="date" />
      <BaseCampo v-model="hasta" etiqueta="Hasta" tipo="date" />
      <BaseSelector v-model="categoria" etiqueta="Categoría" :opciones="OPCIONES" />
    </div>

    <BaseAviso v-if="rangoInvalido" tipo="error">
      Elegí las dos fechas, con "Desde" antes que "Hasta".
    </BaseAviso>

    <p v-else-if="cargando" class="resumen__estado" role="status">Cargando el resumen…</p>

    <div v-else-if="error" class="resumen__error">
      <BaseAviso tipo="error">{{ error }}</BaseAviso>
      <BaseBoton variante="secundario" @click="cargar">Reintentar</BaseBoton>
    </div>

    <p v-else-if="!visibles.length" class="resumen__estado">No se vendió nada en esas fechas.</p>

    <table v-else class="tabla">
      <caption class="resumen__oculto">
        Lo vendido de cada producto
      </caption>
      <thead>
        <tr>
          <th scope="col">Producto</th>
          <th scope="col" class="tabla__numero">Unidades</th>
          <th scope="col" class="tabla__numero">Importe</th>
        </tr>
      </thead>
      <tbody>
        <tr
          v-for="linea in visibles"
          :key="`${linea.producto_id ?? 'libre'}-${linea.forma ?? ''}-${linea.nombre}`"
        >
          <th scope="row">
            {{ nombreConForma(linea.nombre, linea.forma) }}
            <span v-if="linea.categoria === null" class="tabla__libre">ítem libre</span>
          </th>
          <td class="tabla__numero">{{ formatearUnidades(linea.unidades) }}</td>
          <td class="tabla__numero">{{ formatearPrecio(linea.importe) }}</td>
        </tr>
      </tbody>
      <tfoot>
        <tr>
          <th scope="row">Total</th>
          <td class="tabla__numero">{{ formatearUnidades(totalUnidades) }}</td>
          <td class="tabla__numero">{{ formatearPrecio(totalImporte) }}</td>
        </tr>
      </tfoot>
    </table>
  </div>
</template>

<style scoped>
.resumen {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-5);
  max-width: 48rem;
}

.resumen__titulo {
  font-size: var(--tamano-titulo);
}

.resumen__filtros {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(11rem, 1fr));
  gap: var(--espacio-3);
}

.resumen__estado {
  color: var(--texto-suave);
}

.resumen__error {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--espacio-3);
}

.tabla {
  width: 100%;
  overflow: hidden;
  background: var(--crema-claro);
  border-collapse: collapse;
  border-radius: var(--redondeo-grande);
  box-shadow: var(--sombra);
  font-variant-numeric: tabular-nums;
}

.tabla th,
.tabla td {
  padding: var(--espacio-3) var(--espacio-4);
  text-align: left;
}

.tabla thead th {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
  font-weight: 600;
}

.tabla tbody tr {
  border-top: 1px solid var(--crema-borde);
}

.tabla tbody th {
  font-weight: 600;
}

.tabla tfoot tr {
  border-top: 2px solid var(--texto);
  font-weight: 700;
}

.tabla .tabla__numero {
  text-align: right;
  white-space: nowrap;
}

.tabla__libre {
  margin-left: var(--espacio-2);
  color: var(--texto-suave);
  font-size: 0.75rem;
  font-weight: 400;
}

.resumen__oculto {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip-path: inset(50%);
}
</style>
