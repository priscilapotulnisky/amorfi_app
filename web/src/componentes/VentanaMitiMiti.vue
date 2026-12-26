<script setup lang="ts">
/**
 * Sumar un miti miti al pedido: mitad de una pizza y mitad de otra.
 * El precio lo calcula la API (la mitad de cada una, redondeado hacia arriba a $500).
 */
import { computed, ref } from 'vue'

import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseSelector from '@/componentes/BaseSelector.vue'
import BaseVentana from '@/componentes/BaseVentana.vue'
import { usePedido } from '@/almacenes/pedido'
import type { Producto } from '@/servicios/catalogo'

const props = defineProps<{ pizzas: Producto[] }>()
const emit = defineEmits<{ cerrar: [] }>()

const pedido = usePedido()
const primera = ref('')
const segunda = ref('')
const errores = ref<{ primera?: string; segunda?: string }>({})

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
  }
  if (!a || !b || Object.keys(errores.value).length) return

  pedido.sumarMitiMiti(a, b)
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
