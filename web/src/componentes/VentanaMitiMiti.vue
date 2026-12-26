<script setup lang="ts">
/**
 * Sumar un miti miti al pedido: mitad de una pizza y mitad de otra, a la piedra o al
 * molde (la forma es de la pizza entera).
 * El precio lo calcula la API (la mitad de cada una, redondeado hacia arriba a $500).
 */
import { computed, ref } from 'vue'

import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseSelector from '@/componentes/BaseSelector.vue'
import BaseVentana from '@/componentes/BaseVentana.vue'
import { usePedido } from '@/almacenes/pedido'
import type { Producto } from '@/servicios/catalogo'
import type { FormaDePizza } from '@/servicios/ventas'
import { FORMAS } from '@/utilidades/carta'

const props = defineProps<{ pizzas: Producto[] }>()
const emit = defineEmits<{ cerrar: [] }>()

const pedido = usePedido()
const primera = ref('')
const segunda = ref('')
const forma = ref<FormaDePizza | null>(null)
const errores = ref<{ primera?: string; segunda?: string; forma?: string }>({})

const opciones = computed(() =>
  [...props.pizzas]
    .sort((a, b) => a.nombre.localeCompare(b.nombre, 'es'))
    .map((p) => ({ valor: String(p.id), texto: p.nombre })),
)

const buscar = (id: string) => props.pizzas.find((p) => String(p.id) === id)

function sumar() {
  const a = buscar(primera.value)
  const b = buscar(segunda.value)
  errores.value = {
    ...(!a && { primera: 'Elegí la pizza.' }),
    ...(!b && { segunda: 'Elegí la pizza.' }),
    ...(a && b && a.id === b.id && { segunda: 'Elegí una pizza distinta de la primera.' }),
    ...(!forma.value && { forma: 'Elegí si es a la piedra o al molde.' }),
  }
  if (!a || !b || !forma.value || Object.keys(errores.value).length) return

  pedido.sumarMitiMiti(a, b, forma.value)
  emit('cerrar')
}
</script>

<template>
  <BaseVentana titulo="Miti miti" @cerrar="emit('cerrar')">
    <form class="formulario" novalidate @submit.prevent="sumar">
      <BaseSelector
        v-model="primera"
        etiqueta="Una mitad"
        :opciones="opciones"
        texto-vacio="Elegí una pizza"
        :error="errores.primera"
      />
      <BaseSelector
        v-model="segunda"
        etiqueta="La otra mitad"
        :opciones="opciones"
        texto-vacio="Elegí una pizza"
        :error="errores.segunda"
      />
      <fieldset class="formas" :aria-describedby="errores.forma ? 'error-de-forma' : undefined">
        <legend class="formas__titulo">La pizza</legend>
        <div class="formas__opciones">
          <label v-for="opcion in FORMAS" :key="opcion.forma" class="formas__opcion">
            <input v-model="forma" type="radio" name="forma" :value="opcion.forma" />
            <span>{{ opcion.texto }}</span>
          </label>
        </div>
        <p v-if="errores.forma" id="error-de-forma" class="formas__error">{{ errores.forma }}</p>
      </fieldset>
      <p class="formulario__nota">
        Sale la mitad de cada una, redondeado hacia arriba a $500. No entra en promos.
      </p>
      <div class="formulario__acciones">
        <BaseBoton variante="secundario" @click="emit('cerrar')">Cancelar</BaseBoton>
        <BaseBoton tipo="submit">Sumar al pedido</BaseBoton>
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

.formas {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-2);
  margin: 0;
  padding: 0;
  border: none;
}

.formas__titulo {
  padding: 0;
  font-weight: 600;
}

.formas__opciones {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--espacio-2);
}

.formas__opcion {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: var(--espacio-2);
  min-height: var(--alto-tocable);
  border: 2px solid var(--crema-borde);
  border-radius: var(--redondeo);
  font-weight: 600;
  cursor: pointer;
}

.formas__opcion:has(input:checked) {
  border-color: var(--rojo-fuerte);
  background: var(--rojo-suave);
}

.formas__opcion input {
  margin: 0;
  accent-color: var(--rojo-fuerte);
}

.formas__error {
  color: var(--rojo-oscuro);
  font-size: var(--tamano-chico);
}

.formulario__nota {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
}

.formulario__acciones {
  display: flex;
  justify-content: flex-end;
  gap: var(--espacio-3);
}
</style>
