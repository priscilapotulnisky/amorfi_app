<script setup lang="ts">
/**
 * Las cajas (la abierta y las cerradas), de la más nueva a la más vieja, de a páginas.
 * Al tocar una se ven sus números, sus gastos y sus ingresos, y desde ahí sus ventas;
 * también se puede imprimir su resumen en la impresora de tickets.
 */
import { onMounted, ref } from 'vue'

import { useImpresion } from '@/almacenes/impresion'
import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseVentana from '@/componentes/BaseVentana.vue'
import ListaDeGastos from '@/componentes/ListaDeGastos.vue'
import ResumenDeCaja from '@/componentes/ResumenDeCaja.vue'
import { ErrorDeApi } from '@/servicios/api'
import { listarCajas, type Caja } from '@/servicios/caja'
import { formatearFechaYHora, formatearHora, formatearPrecio } from '@/utilidades/formato'

const emit = defineEmits<{ verVentas: [caja: Caja] }>()

const POR_PAGINA = 20

const impresion = useImpresion()

const cajas = ref<Caja[]>([])
const total = ref(0)
const pagina = ref(1)
const cargando = ref(true)
const cargandoMas = ref(false)
const error = ref('')
// La caja que se está mirando en detalle (o null si la ventana está cerrada).
const elegida = ref<Caja | null>(null)

/** El horario de una caja, ej.: "vie, 26 dic, 11:05 a 22:30" (o "… · abierta"). */
function horario(caja: Caja): string {
  const desde = formatearFechaYHora(caja.abierta_en)
  return caja.cerrada_en ? `${desde} a ${formatearHora(caja.cerrada_en)}` : `${desde} · abierta`
}

async function cargar() {
  cargando.value = true
  error.value = ''
  try {
    const resultado = await listarCajas(1, POR_PAGINA)
    cajas.value = resultado.resultados
    total.value = resultado.total
    pagina.value = 1
  } catch (e) {
    error.value = e instanceof ErrorDeApi ? e.message : 'No se pudieron cargar las cajas.'
  } finally {
    cargando.value = false
  }
}

async function verMas() {
  cargandoMas.value = true
  try {
    const resultado = await listarCajas(pagina.value + 1, POR_PAGINA)
    cajas.value.push(...resultado.resultados)
    total.value = resultado.total
    pagina.value++
  } catch (e) {
    error.value = e instanceof ErrorDeApi ? e.message : 'No se pudieron cargar más cajas.'
  } finally {
    cargandoMas.value = false
  }
}

function verVentas(caja: Caja) {
  elegida.value = null
  emit('verVentas', caja)
}

onMounted(cargar)
</script>

<template>
  <div class="cajas">
    <p v-if="cargando" class="cajas__estado" role="status">Cargando las cajas…</p>

    <div v-else-if="error && !cajas.length" class="cajas__error">
      <BaseAviso tipo="error">{{ error }}</BaseAviso>
      <BaseBoton variante="secundario" @click="cargar">Reintentar</BaseBoton>
    </div>

    <p v-else-if="!cajas.length" class="cajas__estado">Todavía no hay cajas.</p>

    <template v-else>
      <ul class="cajas__lista">
        <li v-for="caja in cajas" :key="caja.id">
          <button type="button" class="caja" @click="elegida = caja">
            <span class="caja__texto">
              <span class="caja__horario">{{ horario(caja) }}</span>
              <span class="caja__datos">
                {{ caja.cantidad_de_ventas }}
                {{ caja.cantidad_de_ventas === 1 ? 'venta' : 'ventas' }}
              </span>
            </span>
            <span v-if="caja.abierta" class="caja__abierta">Abierta</span>
            <span class="caja__total">{{ formatearPrecio(caja.total_vendido) }}</span>
          </button>
        </li>
      </ul>

      <BaseAviso v-if="error" tipo="error">{{ error }}</BaseAviso>
      <BaseBoton
        v-if="cajas.length < total"
        variante="secundario"
        :cargando="cargandoMas"
        @click="verMas"
      >
        Ver más ({{ total - cajas.length }})
      </BaseBoton>
    </template>

    <BaseVentana v-if="elegida" :titulo="`Caja: ${horario(elegida)}`" @cerrar="elegida = null">
      <div class="detalle">
        <ResumenDeCaja :caja="elegida" />
        <h3 class="detalle__subtitulo">Gastos</h3>
        <ListaDeGastos :gastos="elegida.gastos" />
        <template v-if="elegida.ingresos.length">
          <h3 class="detalle__subtitulo">Ingresos</h3>
          <ListaDeGastos :gastos="elegida.ingresos" tipo="ingreso" />
        </template>
        <div class="detalle__acciones">
          <BaseBoton variante="secundario" @click="elegida = null">Cerrar</BaseBoton>
          <BaseBoton variante="secundario" @click="impresion.imprimirCaja(elegida)">
            Imprimir
          </BaseBoton>
          <BaseBoton @click="verVentas(elegida)">Ver sus ventas</BaseBoton>
        </div>
      </div>
    </BaseVentana>
  </div>
</template>

<style scoped>
.cajas {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-4);
}

.cajas__estado {
  color: var(--texto-suave);
}

.cajas__error {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--espacio-3);
}

.cajas__lista {
  margin: 0;
  padding: 0;
  overflow: hidden;
  background: var(--crema-claro);
  border-radius: var(--redondeo-grande);
  box-shadow: var(--sombra);
  list-style: none;
}

.caja {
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

.caja:hover {
  background: var(--crema);
}

li + li .caja {
  border-top: 1px solid var(--crema-borde);
}

.caja__texto {
  display: flex;
  flex: 1;
  flex-direction: column;
  min-width: 0;
}

.caja__horario {
  font-weight: 600;
}

.caja__datos {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
}

.caja__abierta {
  padding: 0 var(--espacio-2);
  background: var(--verde-suave);
  border-radius: 999px;
  color: var(--verde);
  font-size: 0.75rem;
  font-weight: 600;
}

.caja__total {
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

.detalle {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-4);
}

.detalle__subtitulo {
  font-size: var(--tamano-normal);
}

.detalle__acciones {
  display: flex;
  flex-wrap: wrap;
  justify-content: flex-end;
  gap: var(--espacio-3);
}
</style>
