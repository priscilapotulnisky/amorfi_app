<script setup lang="ts">
/**
 * Cargar un gasto en la caja abierta (qué fue, cuánto y con qué se pagó), o un ingreso
 * con tipo="ingreso" (plata que entra sin ser una venta, ej.: alguien trae cambio).
 */
import { computed, reactive, ref } from 'vue'

import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseCampo from '@/componentes/BaseCampo.vue'
import BaseVentana from '@/componentes/BaseVentana.vue'
import { ErrorDeApi } from '@/servicios/api'
import { cargarGasto, cargarIngreso, type Gasto, type MedioDePago } from '@/servicios/caja'
import { leerPrecio } from '@/utilidades/productos'

const props = withDefaults(defineProps<{ tipo?: 'gasto' | 'ingreso' }>(), { tipo: 'gasto' })
const emit = defineEmits<{ guardado: [movimiento: Gasto]; cerrar: [] }>()

const TEXTOS = {
  gasto: {
    titulo: 'Cargar gasto',
    descripcion: 'En qué se gastó (ej.: Hielo, Verdulería)',
    faltaDescripcion: 'Escribí en qué se gastó.',
    medio: 'Se pagó con',
    noSePudo: 'No se pudo guardar el gasto.',
  },
  ingreso: {
    titulo: 'Cargar ingreso',
    descripcion: 'De dónde viene (ej.: Cambio que trajo Juan)',
    faltaDescripcion: 'Escribí de dónde viene la plata.',
    medio: 'Entró en',
    noSePudo: 'No se pudo guardar el ingreso.',
  },
}
const textos = computed(() => TEXTOS[props.tipo])

// El mismo tope que controla la API.
const LARGO_MAXIMO_DESCRIPCION = 200

const MEDIOS: { medio: MedioDePago; texto: string }[] = [
  { medio: 'efectivo', texto: 'Efectivo' },
  { medio: 'transferencia', texto: 'Mercado Pago' },
]

const formulario = reactive({ descripcion: '', monto: '', medio: 'efectivo' as MedioDePago })
const errores = ref<{ descripcion?: string; monto?: string }>({})
const errorGeneral = ref('')
const guardando = ref(false)

async function guardar() {
  errorGeneral.value = ''
  const descripcion = formulario.descripcion.trim()
  const monto = leerPrecio(formulario.monto)
  errores.value = {
    ...(!descripcion && { descripcion: textos.value.faltaDescripcion }),
    ...(monto === null && { monto: 'Un monto en pesos, sin centavos (ej.: 4500).' }),
  }
  if (!descripcion || monto === null) return

  guardando.value = true
  try {
    const cargar = props.tipo === 'gasto' ? cargarGasto : cargarIngreso
    emit('guardado', await cargar(descripcion, monto, formulario.medio))
  } catch (e) {
    errorGeneral.value = e instanceof ErrorDeApi ? e.message : textos.value.noSePudo
  } finally {
    guardando.value = false
  }
}
</script>

<template>
  <BaseVentana :titulo="textos.titulo" @cerrar="emit('cerrar')">
    <form class="formulario" novalidate @submit.prevent="guardar">
      <BaseAviso v-if="errorGeneral" tipo="error">{{ errorGeneral }}</BaseAviso>

      <BaseCampo
        v-model="formulario.descripcion"
        :etiqueta="textos.descripcion"
        requerido
        :largo-maximo="LARGO_MAXIMO_DESCRIPCION"
        :error="errores.descripcion"
      />
      <BaseCampo
        v-model="formulario.monto"
        etiqueta="Monto"
        teclado="numeric"
        requerido
        :error="errores.monto"
      />

      <fieldset class="formulario__medios">
        <legend class="formulario__etiqueta">{{ textos.medio }}</legend>
        <label v-for="opcion in MEDIOS" :key="opcion.medio" class="formulario__medio">
          <input v-model="formulario.medio" type="radio" name="medio" :value="opcion.medio" />
          {{ opcion.texto }}
        </label>
      </fieldset>

      <div class="formulario__acciones">
        <BaseBoton variante="secundario" @click="emit('cerrar')">Cancelar</BaseBoton>
        <BaseBoton tipo="submit" :cargando="guardando">Guardar</BaseBoton>
      </div>
    </form>
  </BaseVentana>
</template>

<style scoped>
.formulario {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-4);
}

.formulario__medios {
  display: flex;
  flex-wrap: wrap;
  gap: var(--espacio-2) var(--espacio-5);
  margin: 0;
  padding: 0;
  border: none;
}

.formulario__etiqueta {
  width: 100%;
  margin-bottom: var(--espacio-2);
  padding: 0;
  font-size: var(--tamano-chico);
  font-weight: 600;
}

.formulario__medio {
  display: flex;
  align-items: center;
  gap: var(--espacio-2);
  cursor: pointer;
}

.formulario__medio input {
  width: 1.25rem;
  height: 1.25rem;
  margin: 0;
  accent-color: var(--rojo-fuerte);
}

.formulario__acciones {
  display: flex;
  justify-content: flex-end;
  gap: var(--espacio-3);
}
</style>
