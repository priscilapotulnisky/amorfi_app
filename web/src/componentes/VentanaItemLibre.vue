<script setup lang="ts">
/**
 * Sumar un ítem libre al pedido: algo que no está en la carta (un adicional, una
 * vianda, el baño...), con nombre y precio escritos a mano. No va al catálogo, no
 * entra en promos y no descuenta stock.
 */
import { reactive, ref } from 'vue'

import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseCampo from '@/componentes/BaseCampo.vue'
import BaseVentana from '@/componentes/BaseVentana.vue'
import { usePedido } from '@/almacenes/pedido'
import { LARGO_MAXIMO_NOMBRE, leerPrecio } from '@/utilidades/productos'

const emit = defineEmits<{ cerrar: [] }>()

const pedido = usePedido()
const formulario = reactive({ nombre: '', precio: '' })
const errores = ref<{ nombre?: string; precio?: string }>({})

function sumar() {
  const nombre = formulario.nombre.trim()
  const precio = leerPrecio(formulario.precio)
  errores.value = {
    ...(!nombre && { nombre: 'Escribí qué es.' }),
    ...(precio === null && { precio: 'Un precio en pesos, sin centavos (ej.: 500).' }),
  }
  if (!nombre || precio === null) return

  pedido.sumarLibre(nombre, precio)
  emit('cerrar')
}
</script>

<template>
  <BaseVentana titulo="Ítem libre" @cerrar="emit('cerrar')">
    <form class="formulario" novalidate @submit.prevent="sumar">
      <BaseCampo
        v-model="formulario.nombre"
        etiqueta="Qué es (ej.: Baño, Adicional de queso)"
        requerido
        :largo-maximo="LARGO_MAXIMO_NOMBRE"
        :error="errores.nombre"
      />
      <BaseCampo
        v-model="formulario.precio"
        etiqueta="Precio"
        teclado="numeric"
        requerido
        :error="errores.precio"
      />
      <p class="formulario__nota">Mismo precio en efectivo y por transferencia.</p>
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
