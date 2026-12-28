<script setup lang="ts">
/*
  El stock de lo que lo lleva (empanadas, fatay y postres), por categoría.
  Lo que no queda o queda poco se marca. Lo ven los dos roles.
  "Cargar producción" pone un campo al lado de cada producto para anotar cuántas se
  cocinaron; se guarda todo junto (si algo está mal, no se guarda nada).
  "Cargar salida" funciona igual, pero resta: es lo que sale sin venderse (un regalo, lo
  que come el personal), con su motivo y una nota opcional. No toca la caja.
  Abajo, las salidas de hoy, que se pueden anular (el stock vuelve).
*/
import { computed, onMounted, ref } from 'vue'

import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseCampo from '@/componentes/BaseCampo.vue'
import BaseSelector from '@/componentes/BaseSelector.vue'
import ListaDeSalidas from '@/componentes/ListaDeSalidas.vue'
import VentanaDeConfirmacion from '@/componentes/VentanaDeConfirmacion.vue'
import { ErrorDeApi } from '@/servicios/api'
import {
  anularSalida,
  cargarProduccion,
  cargarSalida,
  consultarStock,
  listarSalidas,
  type MotivoDeSalida,
  type Salida,
  type StockDeProducto,
} from '@/servicios/stock'
import {
  agruparStock,
  describirItems,
  leerProduccion,
  nivelDeStock,
  TEXTO_DEL_MOTIVO,
} from '@/utilidades/stock'

const stock = ref<StockDeProducto[]>([])
const cargando = ref(true)
const error = ref('')
const busqueda = ref('')

const grupos = computed(() => agruparStock(stock.value, busqueda.value))

// La carga (de producción, que suma, o de una salida, que resta): si está abierta y lo
// que se escribió en cada producto.
const modo = ref<'produccion' | 'salida' | null>(null)
const escritas = ref<Record<number, string>>({})
const erroresDeProduccion = ref<Record<number, string>>({})
const guardando = ref(false)
const errorAlGuardar = ref('')
const exito = ref('')

// Solo para las salidas: el motivo y la nota.
const motivo = ref<MotivoDeSalida>('regalo')
const nota = ref('')
const OPCIONES_DE_MOTIVO = Object.entries(TEXTO_DEL_MOTIVO).map(([valor, texto]) => ({
  valor,
  texto,
}))

const produccion = computed(() => leerProduccion(escritas.value))
const unidadesAnotadas = computed(() =>
  produccion.value.items.reduce((total, item) => total + item.cantidad, 0),
)

function empezarCarga(nuevo: 'produccion' | 'salida') {
  escritas.value = {}
  erroresDeProduccion.value = {}
  errorAlGuardar.value = ''
  exito.value = ''
  motivo.value = 'regalo'
  nota.value = ''
  modo.value = nuevo
}

function cancelarCarga() {
  modo.value = null
}

/** El aviso de éxito, ej.: "Se sumaron 30 unidades al stock." o "Salió 1 unidad del stock." */
function textoDeExito(unidades: number): string {
  if (modo.value === 'salida') {
    return unidades === 1 ? 'Salió 1 unidad del stock.' : `Salieron ${unidades} unidades del stock.`
  }
  return `Se ${unidades === 1 ? 'sumó 1 unidad' : `sumaron ${unidades} unidades`} al stock.`
}

async function guardar() {
  errorAlGuardar.value = ''
  const { items, errores } = produccion.value
  erroresDeProduccion.value = errores
  if (Object.keys(errores).length) return
  if (!items.length) {
    errorAlGuardar.value =
      modo.value === 'salida'
        ? 'Anotá cuántas salen de al menos un producto.'
        : 'Anotá cuántas se cocinaron de al menos un producto.'
    return
  }

  guardando.value = true
  try {
    if (modo.value === 'salida') {
      await cargarSalida({ items, motivo: motivo.value, nota: nota.value.trim() || undefined })
      await Promise.all([refrescarStock(), cargarSalidas()])
    } else {
      stock.value = await cargarProduccion(items)
    }
    exito.value = textoDeExito(unidadesAnotadas.value)
    modo.value = null
  } catch (e) {
    const queEra = modo.value === 'salida' ? 'la salida' : 'la producción'
    errorAlGuardar.value = e instanceof ErrorDeApi ? e.message : `No se pudo guardar ${queEra}.`
  } finally {
    guardando.value = false
  }
}

// --- Las salidas de hoy ---

const salidas = ref<Salida[]>([])
const errorDeSalidas = ref('')
const aAnular = ref<Salida | null>(null)

async function cargarSalidas() {
  try {
    salidas.value = await listarSalidas()
    errorDeSalidas.value = ''
  } catch {
    errorDeSalidas.value = 'No se pudieron cargar las salidas de hoy.'
  }
}

/** Vuelve a pedir el stock sin mostrar "Cargando…" (si falla, quedan los números de antes). */
async function refrescarStock() {
  try {
    stock.value = await consultarStock()
  } catch {
    // "Reintentar" no hace falta: el próximo cambio o al volver a entrar se actualiza.
  }
}

async function anularLaElegida() {
  if (aAnular.value) await anularSalida(aAnular.value.id)
}

async function alAnular() {
  aAnular.value = null
  exito.value = ''
  await Promise.all([refrescarStock(), cargarSalidas()])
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

onMounted(() => Promise.all([cargar(), cargarSalidas()]))
</script>

<template>
  <div class="stock">
    <div class="stock__encabezado">
      <h1 class="stock__titulo">Stock</h1>
      <div v-if="!modo && !cargando && !error" class="stock__botones">
        <BaseBoton variante="secundario" @click="empezarCarga('salida')">Cargar salida</BaseBoton>
        <BaseBoton @click="empezarCarga('produccion')">Cargar producción</BaseBoton>
      </div>
    </div>

    <BaseAviso v-if="exito" tipo="exito">{{ exito }}</BaseAviso>
    <BaseAviso v-if="modo === 'produccion'" tipo="info">
      Anotá cuántas se cocinaron de cada producto (los que dejes vacíos no cambian).
    </BaseAviso>
    <BaseAviso v-if="modo === 'salida'" tipo="info">
      Anotá cuántas salen sin venderse (un regalo, lo que come el personal). No toca la caja. Si no
      alcanza el stock, lo que falta se anota como producción.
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
            <label
              v-if="modo"
              class="fila__carga"
              :class="{ 'fila__carga--salida': modo === 'salida' }"
            >
              <span aria-hidden="true">{{ modo === 'salida' ? '−' : '+' }}</span>
              <input
                v-model="escritas[producto.producto_id]"
                class="fila__entrada"
                :class="{ 'fila__entrada--con-error': erroresDeProduccion[producto.producto_id] }"
                inputmode="numeric"
                autocomplete="off"
                :aria-label="`${modo === 'salida' ? 'Salen' : 'Cocinadas'} de ${producto.nombre}`"
                :aria-invalid="erroresDeProduccion[producto.producto_id] ? true : undefined"
              />
            </label>
            <p v-if="erroresDeProduccion[producto.producto_id]" class="fila__error">
              {{ erroresDeProduccion[producto.producto_id] }}
            </p>
          </li>
        </ul>
      </section>

      <form v-if="modo" class="carga" novalidate @submit.prevent="guardar">
        <BaseAviso v-if="errorAlGuardar" tipo="error">{{ errorAlGuardar }}</BaseAviso>
        <div class="carga__barra">
          <div v-if="modo === 'salida'" class="carga__datos">
            <BaseSelector v-model="motivo" etiqueta="Motivo" :opciones="OPCIONES_DE_MOTIVO" />
            <BaseCampo v-model="nota" etiqueta="Nota (opcional)" :largo-maximo="200" />
          </div>
          <p class="carga__resumen" aria-live="polite">
            <template v-if="produccion.items.length">
              Vas a {{ modo === 'salida' ? 'restar' : 'sumar' }}
              <strong>{{ unidadesAnotadas }}</strong>
              {{ unidadesAnotadas === 1 ? 'unidad' : 'unidades' }} en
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

      <section v-if="!modo" class="stock__grupo" aria-labelledby="titulo-salidas">
        <h2 id="titulo-salidas" class="stock__subtitulo">Salidas de hoy</h2>
        <BaseAviso v-if="errorDeSalidas" tipo="error">{{ errorDeSalidas }}</BaseAviso>
        <ListaDeSalidas v-else :salidas="salidas" @anular="aAnular = $event" />
      </section>
    </template>

    <VentanaDeConfirmacion
      v-if="aAnular"
      titulo="Anular salida"
      texto-del-boton="Anular salida"
      :accion="anularLaElegida"
      @hecho="alAnular"
      @cerrar="aAnular = null"
    >
      <p>
        ¿Anular la salida de <strong>{{ describirItems(aAnular.items) }}</strong> ({{
          TEXTO_DEL_MOTIVO[aAnular.motivo]
        }})? Esas unidades vuelven al stock, pero queda registrada.
      </p>
    </VentanaDeConfirmacion>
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

.stock__botones {
  display: flex;
  flex-wrap: wrap;
  gap: var(--espacio-2);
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

.fila__carga--salida {
  color: var(--rojo-oscuro);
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

.carga__datos {
  display: grid;
  flex-basis: 100%;
  grid-template-columns: repeat(auto-fit, minmax(12rem, 1fr));
  gap: var(--espacio-3);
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
