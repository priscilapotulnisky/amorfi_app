<script setup lang="ts">
/**
 * Editar una promo (solo el administrador): sus precios, si vale por transferencia
 * y si está activa. Lo que lleva cada promo no se cambia (las ventas hechas lo guardan).
 */
import { reactive, ref } from 'vue'

import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseCampo from '@/componentes/BaseCampo.vue'
import BaseVentana from '@/componentes/BaseVentana.vue'
import { ErrorDeApi } from '@/servicios/api'
import { modificarPromo, type Promo } from '@/servicios/catalogo'
import {
  cambiosDePromo,
  controlarPromo,
  formularioDePromo,
  type ErroresDePromo,
} from '@/utilidades/promos'

const props = defineProps<{ promo: Promo }>()
const emit = defineEmits<{ guardado: [promo: Promo]; cerrar: [] }>()

const formulario = reactive(formularioDePromo(props.promo))
const errores = ref<ErroresDePromo>({})
const errorGeneral = ref('')
const guardando = ref(false)

async function guardar() {
  errorGeneral.value = ''
  errores.value = controlarPromo(formulario)
  if (Object.keys(errores.value).length) return

  const cambios = cambiosDePromo(props.promo, formulario)
  // Si no cambió nada, no hay nada que guardar.
  if (!Object.keys(cambios).length) return emit('cerrar')

  guardando.value = true
  try {
    emit('guardado', await modificarPromo(props.promo.id, cambios))
  } catch (error) {
    errorGeneral.value =
      error instanceof ErrorDeApi ? error.message : 'Algo salió mal. Probá de nuevo.'
  } finally {
    guardando.value = false
  }
}
</script>

<template>
  <BaseVentana :titulo="`Editar ${promo.nombre}`" @cerrar="emit('cerrar')">
    <form class="formulario" novalidate @submit.prevent="guardar">
      <BaseAviso v-if="errorGeneral" tipo="error">{{ errorGeneral }}</BaseAviso>

      <p class="formulario__nota">{{ promo.descripcion }}</p>

      <BaseCampo
        v-model="formulario.precioEfectivo"
        etiqueta="Precio en efectivo"
        teclado="numeric"
        requerido
        :error="errores.precioEfectivo"
      />

      <label class="formulario__interruptor">
        <input v-model="formulario.porTransferencia" type="checkbox" />
        <span>
          <strong>También por transferencia</strong>
          <span class="formulario__nota">Sin marcar, la promo vale solo en efectivo.</span>
        </span>
      </label>

      <BaseCampo
        v-if="formulario.porTransferencia"
        v-model="formulario.precioTransferencia"
        etiqueta="Precio por transferencia"
        teclado="numeric"
        requerido
        :error="errores.precioTransferencia"
      />

      <label class="formulario__interruptor">
        <input v-model="formulario.activo" type="checkbox" />
        <span>
          <strong>Activa</strong>
          <span class="formulario__nota">Desactivada, no se aplica en las ventas.</span>
        </span>
      </label>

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

.formulario__nota {
  display: block;
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
}

.formulario__interruptor {
  display: flex;
  align-items: flex-start;
  gap: var(--espacio-3);
  cursor: pointer;
}

.formulario__interruptor input {
  width: 1.5rem;
  height: 1.5rem;
  margin: 0;
  accent-color: var(--rojo-fuerte);
}

.formulario__acciones {
  display: flex;
  justify-content: flex-end;
  gap: var(--espacio-3);
  margin-top: var(--espacio-2);
}
</style>
