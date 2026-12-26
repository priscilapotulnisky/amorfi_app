<script setup lang="ts">
/*
  La caja del día: sus números, cuánto debería haber en cada medio y los gastos (que se
  cargan y se anulan acá). Si no hay ninguna abierta, deja abrirla. La ven y la manejan
  los dos roles. Al cerrarla, muestra la foto del cierre y deja abrir la siguiente.
  Si quedan pedidos por cobrar, el cierre lo avisa (se puede cerrar igual: los pedidos
  no son de ninguna caja y se cobran con la siguiente).
*/
import { onMounted, ref } from 'vue'

import AperturaDeCaja from '@/componentes/AperturaDeCaja.vue'
import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseTarjeta from '@/componentes/BaseTarjeta.vue'
import ListaDeGastos from '@/componentes/ListaDeGastos.vue'
import ResumenDeCaja from '@/componentes/ResumenDeCaja.vue'
import VentanaDeConfirmacion from '@/componentes/VentanaDeConfirmacion.vue'
import VentanaGasto from '@/componentes/VentanaGasto.vue'
import { ErrorDeApi } from '@/servicios/api'
import {
  anularGasto,
  cerrarCaja,
  consultarCajaAbierta,
  type Caja,
  type Gasto,
} from '@/servicios/caja'
import { listarPedidosPendientes } from '@/servicios/pedidos'
import { formatearFechaYHora, formatearHora, formatearPrecio } from '@/utilidades/formato'

const caja = ref<Caja | null>(null)
const cargando = ref(true)
const error = ref('')
// Las ventanas: cargar un gasto, o confirmar la anulación de uno.
const cargandoGasto = ref(false)
const gastoAAnular = ref<Gasto | null>(null)
const confirmandoCierre = ref(false)
// La caja que se acaba de cerrar (su foto), hasta que se abre la siguiente.
const cerrada = ref<Caja | null>(null)
const abriendoOtra = ref(false)
// Cuántos pedidos quedan sin cobrar al momento de cerrar (null: no se pudo saber).
const pedidosSinCobrar = ref<number | null>(null)

/** Vuelve a pedir la caja sin mostrar "Cargando…" (después de un gasto, para ver los números nuevos). */
async function refrescar() {
  try {
    caja.value = await consultarCajaAbierta()
  } catch {
    // Si falla, quedan los números de antes; "Actualizar" deja volver a intentar.
  }
}

async function alCargarGasto() {
  cargandoGasto.value = false
  await refrescar()
}

/** La acción que confirma la ventana: anular el gasto elegido. */
async function anularElElegido() {
  if (gastoAAnular.value) await anularGasto(gastoAAnular.value.id)
}

async function alAnularGasto() {
  gastoAAnular.value = null
  await refrescar()
}

/** Cuántos pedidos faltan cobrar; si no se puede saber, no se avisa (el cierre sigue igual). */
async function contarPedidosSinCobrar() {
  try {
    pedidosSinCobrar.value = (await listarPedidosPendientes()).length
  } catch {
    pedidosSinCobrar.value = null
  }
}

/** Antes de confirmar, los números al día (alguien pudo haber vendido mientras tanto). */
async function pedirCierre() {
  await Promise.all([refrescar(), contarPedidosSinCobrar()])
  confirmandoCierre.value = true
}

/** La acción que confirma la ventana: cerrar la caja. */
async function cerrarLaCaja() {
  cerrada.value = await cerrarCaja()
}

function alCerrar() {
  confirmandoCierre.value = false
  caja.value = null
  abriendoOtra.value = false
}

function alAbrir(abierta: Caja) {
  caja.value = abierta
  cerrada.value = null
}

async function cargar() {
  cargando.value = true
  error.value = ''
  try {
    caja.value = await consultarCajaAbierta()
  } catch (e) {
    error.value = e instanceof ErrorDeApi ? e.message : 'No se pudo cargar la caja.'
  } finally {
    cargando.value = false
  }
}

onMounted(cargar)
</script>

<template>
  <div class="caja">
    <h1 class="caja__titulo">Caja</h1>

    <p v-if="cargando" class="caja__estado" role="status">Cargando la caja…</p>

    <div v-else-if="error" class="caja__error">
      <BaseAviso tipo="error">{{ error }}</BaseAviso>
      <BaseBoton variante="secundario" @click="cargar">Reintentar</BaseBoton>
    </div>

    <template v-else-if="!caja && cerrada">
      <BaseAviso tipo="exito"
        >Caja cerrada a las {{ formatearHora(cerrada.cerrada_en!) }}.</BaseAviso
      >
      <BaseTarjeta class="caja__tarjeta">
        <div class="caja__encabezado">
          <h2 class="caja__subtitulo">Cierre</h2>
          <span class="caja__desde">
            {{ formatearFechaYHora(cerrada.abierta_en) }} a {{ formatearHora(cerrada.cerrada_en!) }}
          </span>
        </div>
        <ResumenDeCaja :caja="cerrada" />
      </BaseTarjeta>
      <AperturaDeCaja v-if="abriendoOtra" @abierta="alAbrir" />
      <BaseBoton v-else variante="secundario" @click="abriendoOtra = true">
        Abrir otra caja
      </BaseBoton>
    </template>

    <AperturaDeCaja v-else-if="!caja" @abierta="alAbrir" />

    <BaseTarjeta v-else class="caja__tarjeta">
      <div class="caja__encabezado">
        <h2 class="caja__subtitulo">Caja abierta</h2>
        <span class="caja__desde">desde {{ formatearFechaYHora(caja.abierta_en) }}</span>
      </div>
      <ResumenDeCaja :caja="caja" />
      <div class="caja__acciones">
        <BaseBoton variante="secundario" @click="cargar">Actualizar</BaseBoton>
        <BaseBoton variante="peligro" @click="pedirCierre">Cerrar caja</BaseBoton>
      </div>
    </BaseTarjeta>

    <section v-if="caja && !cargando && !error" class="gastos" aria-labelledby="titulo-gastos">
      <div class="gastos__encabezado">
        <h2 id="titulo-gastos" class="caja__subtitulo">Gastos</h2>
        <BaseBoton @click="cargandoGasto = true">Cargar gasto</BaseBoton>
      </div>

      <ListaDeGastos :gastos="caja.gastos" anulables @anular="gastoAAnular = $event" />
    </section>

    <VentanaGasto v-if="cargandoGasto" @guardado="alCargarGasto" @cerrar="cargandoGasto = false" />

    <VentanaDeConfirmacion
      v-if="confirmandoCierre && caja"
      titulo="Cerrar la caja"
      texto-del-boton="Cerrar caja"
      :accion="cerrarLaCaja"
      @hecho="alCerrar"
      @cerrar="confirmandoCierre = false"
    >
      <BaseAviso v-if="pedidosSinCobrar" tipo="error">
        {{
          pedidosSinCobrar === 1
            ? 'Queda 1 pedido sin cobrar.'
            : `Quedan ${pedidosSinCobrar} pedidos sin cobrar.`
        }}
        No entra en estos números: si cerrás, sigue guardado y se cobra con la próxima caja.
      </BaseAviso>
      <p>Al cerrar, estos números quedan guardados:</p>
      <ResumenDeCaja :caja="caja" />
      <BaseAviso tipo="info">
        Después de cerrar, las ventas y los gastos de esta caja ya no se pueden anular.
      </BaseAviso>
    </VentanaDeConfirmacion>

    <VentanaDeConfirmacion
      v-if="gastoAAnular"
      titulo="Anular gasto"
      texto-del-boton="Anular gasto"
      :accion="anularElElegido"
      @hecho="alAnularGasto"
      @cerrar="gastoAAnular = null"
    >
      <p>
        ¿Anular <strong>{{ gastoAAnular.descripcion }}</strong> ({{
          formatearPrecio(gastoAAnular.monto)
        }})? Deja de contar en la caja, pero queda registrado.
      </p>
    </VentanaDeConfirmacion>
  </div>
</template>

<style scoped>
.caja {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-5);
  max-width: 40rem;
}

.caja__titulo {
  font-size: var(--tamano-titulo);
}

.caja__estado {
  color: var(--texto-suave);
}

.caja__error {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--espacio-3);
}

.caja__tarjeta {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--espacio-4);
}

.caja__encabezado {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  gap: var(--espacio-2) var(--espacio-3);
}

.caja__subtitulo {
  font-size: var(--tamano-grande);
}

.caja__desde {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
}

.gastos {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-3);
}

.gastos__encabezado {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--espacio-3);
}

.caja__tarjeta :deep(.resumen) {
  align-self: stretch;
}
</style>
