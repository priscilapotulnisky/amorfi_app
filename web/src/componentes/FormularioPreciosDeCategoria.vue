<script setup lang="ts">
/**
 * Cambiar el precio de toda una categoría de una vez (solo el administrador),
 * por ejemplo todas las empanadas comunes. Solo cambia los productos activos.
 */
import { computed, reactive, ref } from 'vue'

import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseCampo from '@/componentes/BaseCampo.vue'
import BaseVentana from '@/componentes/BaseVentana.vue'
import { ErrorDeApi } from '@/servicios/api'
import { cambiarPreciosDeCategoria, type Categoria, type Producto } from '@/servicios/catalogo'
import { leerPrecio } from '@/utilidades/productos'

const props = defineProps<{ categoria: Categoria; nombre: string; productos: Producto[] }>()
const emit = defineEmits<{
  guardado: [precioEfectivo: number, precioTransferencia: number]
  cerrar: []
}>()

const activos = computed(() => props.productos.filter((p) => p.activo))

// Arranca con el precio actual (el del primer producto activo).
const formulario = reactive({
  efectivo: String(activos.value[0]?.precio_efectivo ?? ''),
  transferencia: String(activos.value[0]?.precio_transferencia ?? ''),
})
const errores = ref<{ efectivo?: string; transferencia?: string }>({})
const errorGeneral = ref('')
const guardando = ref(false)

async function guardar() {
  errorGeneral.value = ''
  const efectivo = leerPrecio(formulario.efectivo)
  const transferencia = leerPrecio(formulario.transferencia)
  const mensaje = 'Un precio en pesos, sin centavos (ej.: 2200).'
  errores.value = {
    ...(efectivo === null && { efectivo: mensaje }),
    ...(transferencia === null && { transferencia: mensaje }),
  }
  if (efectivo === null || transferencia === null) return

  guardando.value = true
  try {
    await cambiarPreciosDeCategoria(props.categoria, efectivo, transferencia)
    emit('guardado', efectivo, transferencia)
  } catch (error) {
    errorGeneral.value =
      error instanceof ErrorDeApi ? error.message : 'Algo salió mal. Probá de nuevo.'
  } finally {
    guardando.value = false
  }
}
</script>

<template>
  <BaseVentana :titulo="`Precios: ${nombre}`" @cerrar="emit('cerrar')">
    <form class="formulario" novalidate @submit.prevent="guardar">
      <BaseAviso v-if="errorGeneral" tipo="error">{{ errorGeneral }}</BaseAviso>

      <BaseAviso tipo="info">
        Cambia el precio de {{ activos.length }}
        {{ activos.length === 1 ? 'producto activo' : 'productos activos' }}. Las ventas ya hechas
        no cambian.
      </BaseAviso>

      <div class="formulario__precios">
        <BaseCampo
          v-model="formulario.efectivo"
          etiqueta="Precio en efectivo"
          teclado="numeric"
          requerido
          :error="errores.efectivo"
        />
        <BaseCampo
          v-model="formulario.transferencia"
          etiqueta="Precio por transferencia"
          teclado="numeric"
          requerido
          :error="errores.transferencia"
        />
      </div>

      <div class="formulario__acciones">
        <BaseBoton variante="secundario" @click="emit('cerrar')">Cancelar</BaseBoton>
        <BaseBoton tipo="submit" :cargando="guardando">Cambiar precios</BaseBoton>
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

.formulario__precios {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(12rem, 1fr));
  gap: var(--espacio-4);
}

.formulario__acciones {
  display: flex;
  justify-content: flex-end;
  gap: var(--espacio-3);
  margin-top: var(--espacio-2);
}
</style>
