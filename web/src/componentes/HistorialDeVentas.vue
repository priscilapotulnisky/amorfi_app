<script setup lang="ts">
/**
 * Las ventas de un día (hoy, por defecto) o de una caja, en orden de llegada y numeradas
 * (1, 2, 3…) para ver rápido cuántas van. Las anuladas se ven tachadas y conservan su
 * número, así los de las demás no se corren. Si hay muchas, llegan de a páginas con "Ver más".
 * Al tocar una, se abre su detalle (y desde ahí se puede anular o corregir: corregir la
 * anula y la lleva a Vender para cobrarla de nuevo).
 */
import { onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'

import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseCampo from '@/componentes/BaseCampo.vue'
import VentanaDetalleDeVenta from '@/componentes/VentanaDetalleDeVenta.vue'
import { usePedido } from '@/almacenes/pedido'
import { ErrorDeApi } from '@/servicios/api'
import type { Caja } from '@/servicios/caja'
import { listarVentas, type Venta } from '@/servicios/ventas'
import { formatearFechaYHora, formatearHora, formatearPrecio } from '@/utilidades/formato'
import { hoyEnArgentina, resumirItems, textoDelPago } from '@/utilidades/historial'

// Con "caja", muestra las ventas de esa caja (en vez de las de un día).
const props = defineProps<{ caja?: Caja | null }>()
const emit = defineEmits<{ quitarCaja: [] }>()

const POR_PAGINA = 50

const router = useRouter()
const pedido = usePedido()

const dia = ref(hoyEnArgentina())
const ventas = ref<Venta[]>([])
const total = ref(0) // cuántas ventas tiene el día (en todas las páginas)
const pagina = ref(1)
const cargando = ref(true)
const cargandoMas = ref(false)
const error = ref('')
// La venta que se está mirando en detalle (o null si la ventana está cerrada).
const elegida = ref<Venta | null>(null)

/** Al anularla, la venta se reemplaza en la lista (queda tachada) y se cierra el detalle. */
function alAnular(anulada: Venta) {
  const indice = ventas.value.findIndex((v) => v.id === anulada.id)
  if (indice !== -1) ventas.value[indice] = anulada
  elegida.value = null
}

/** Ya anulada: Vender la pone en pantalla (con la carta) para cobrarla de nuevo. */
function alCorregir(anulada: Venta) {
  alAnular(anulada)
  pedido.ventaACorregir = anulada
  return router.push({ name: 'vender' })
}

// Cada carga lleva un número: si se cambia de día antes de que llegue la respuesta
// anterior, esa respuesta se descarta.
let ultimaCarga = 0

async function pedirPagina(numero: number) {
  const filtro = props.caja ? { caja_id: props.caja.id } : { desde: dia.value, hasta: dia.value }
  return listarVentas({ ...filtro, pagina: numero, por_pagina: POR_PAGINA })
}

async function cargar() {
  const carga = ++ultimaCarga
  cargando.value = true
  error.value = ''
  try {
    const resultado = await pedirPagina(1)
    if (carga !== ultimaCarga) return
    ventas.value = resultado.resultados
    total.value = resultado.total
    pagina.value = 1
  } catch (e) {
    if (carga !== ultimaCarga) return
    error.value = e instanceof ErrorDeApi ? e.message : 'No se pudo cargar el historial.'
  } finally {
    if (carga === ultimaCarga) cargando.value = false
  }
}

async function verMas() {
  const carga = ultimaCarga
  cargandoMas.value = true
  try {
    const resultado = await pedirPagina(pagina.value + 1)
    if (carga !== ultimaCarga) return
    ventas.value.push(...resultado.resultados)
    total.value = resultado.total
    pagina.value++
  } catch (e) {
    error.value = e instanceof ErrorDeApi ? e.message : 'No se pudieron cargar más ventas.'
  } finally {
    cargandoMas.value = false
  }
}

// Al elegir otro día (y que sea una fecha completa), se carga ese día.
watch(dia, (nuevo) => {
  if (nuevo) cargar()
})

// Al pasar a ver una caja (o volver a ver por día), se vuelve a cargar.
watch(
  () => props.caja?.id,
  () => cargar(),
)

onMounted(cargar)
</script>

<template>
  <div class="historial">
    <div v-if="caja" class="historial__filtros">
      <p class="historial__caja">
        Ventas de la caja abierta el {{ formatearFechaYHora(caja.abierta_en) }}
      </p>
      <BaseBoton variante="secundario" @click="emit('quitarCaja')">Ver por día</BaseBoton>
    </div>

    <div v-else class="historial__filtros">
      <BaseCampo v-model="dia" etiqueta="Día" tipo="date" />
      <BaseBoton
        v-if="dia !== hoyEnArgentina()"
        variante="secundario"
        @click="dia = hoyEnArgentina()"
      >
        Hoy
      </BaseBoton>
    </div>

    <p v-if="cargando" class="historial__estado" role="status">Cargando las ventas…</p>

    <div v-else-if="error && !ventas.length" class="historial__error">
      <BaseAviso tipo="error">{{ error }}</BaseAviso>
      <BaseBoton variante="secundario" @click="cargar">Reintentar</BaseBoton>
    </div>

    <p v-else-if="!ventas.length" class="historial__estado">
      {{ caja ? 'Esa caja no tiene ventas.' : 'No hay ventas ese día.' }}
    </p>

    <template v-else>
      <p class="historial__cuenta">{{ total }} {{ total === 1 ? 'venta' : 'ventas' }}</p>

      <ul class="historial__lista">
        <li v-for="(venta, indice) in ventas" :key="venta.id">
          <button
            type="button"
            class="venta"
            :class="{ 'venta--anulada': venta.anulada }"
            @click="elegida = venta"
          >
            <span class="venta__numero">{{ indice + 1 }}</span>
            <span class="venta__hora">{{ formatearHora(venta.creada_en) }}</span>
            <span class="venta__texto">
              <span class="venta__items">{{ resumirItems(venta) }}</span>
              <span class="venta__datos">
                {{ textoDelPago(venta) }}{{ venta.cliente ? ` · ${venta.cliente}` : ''
                }}{{ venta.anulada ? ' · Anulada' : '' }}
              </span>
            </span>
            <span class="venta__total">{{ formatearPrecio(venta.total) }}</span>
          </button>
        </li>
      </ul>

      <BaseAviso v-if="error" tipo="error">{{ error }}</BaseAviso>
      <BaseBoton
        v-if="ventas.length < total"
        variante="secundario"
        :cargando="cargandoMas"
        @click="verMas"
      >
        Ver más ({{ total - ventas.length }})
      </BaseBoton>
    </template>

    <VentanaDetalleDeVenta
      v-if="elegida"
      :venta="elegida"
      :hay-pedido-en-pantalla="!pedido.vacio"
      @anulada="alAnular"
      @corregida="alCorregir"
      @cerrar="elegida = null"
    />
  </div>
</template>

<style scoped>
.historial {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-5);
}

.historial__caja {
  font-weight: 600;
}

.historial__filtros {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-end;
  gap: var(--espacio-3);
}

.historial__estado,
.historial__cuenta {
  color: var(--texto-suave);
}

.historial__error {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--espacio-3);
}

.historial__lista {
  margin: 0;
  padding: 0;
  overflow: hidden;
  background: var(--crema-claro);
  border-radius: var(--redondeo-grande);
  box-shadow: var(--sombra);
  list-style: none;
}

.venta {
  display: flex;
  align-items: center;
  gap: var(--espacio-3);
  width: 100%;
  padding: var(--espacio-3) var(--espacio-4);
  background: none;
  border: none;
  color: var(--texto);
  text-align: left;
  cursor: pointer;
}

.venta:hover {
  background: var(--crema);
}

li + li .venta {
  border-top: 1px solid var(--crema-borde);
}

.venta__numero {
  display: inline-flex;
  flex-shrink: 0;
  align-items: center;
  justify-content: center;
  min-width: 2.25rem;
  height: 2.25rem;
  padding: 0 var(--espacio-1);
  border-radius: 999px;
  background: var(--rojo-suave);
  color: var(--rojo-oscuro);
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

.venta--anulada .venta__numero {
  background: var(--crema);
  color: var(--texto-suave);
}

.venta__hora {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
  font-variant-numeric: tabular-nums;
}

.venta__texto {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-width: 0;
}

.venta__items {
  font-weight: 600;
  overflow-wrap: anywhere;
}

.venta__datos {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
}

.venta__total {
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;
}

/* Anulada: queda a la vista (no se borra), pero tachada y en gris. */
.venta--anulada .venta__items,
.venta--anulada .venta__total {
  color: var(--texto-suave);
  text-decoration: line-through;
}
</style>
