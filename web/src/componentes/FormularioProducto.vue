<script setup lang="ts">
/**
 * Crear o editar un producto (solo el administrador), en una ventana.
 * Con "producto" edita ese; sin él, crea uno nuevo.
 */
import { computed, reactive, ref, useId } from 'vue'

import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseCampo from '@/componentes/BaseCampo.vue'
import BaseVentana from '@/componentes/BaseVentana.vue'
import { ErrorDeApi } from '@/servicios/api'
import { crearProducto, modificarProducto, type Producto } from '@/servicios/catalogo'
import { CATEGORIAS } from '@/utilidades/carta'
import {
  cambiosRespectoDe,
  categoriasPosibles,
  controlarProducto,
  datosNuevos,
  formularioDesde,
  formularioVacio,
  LARGO_MAXIMO_DESCRIPCION,
  LARGO_MAXIMO_NOMBRE,
  type ErroresDeProducto,
} from '@/utilidades/productos'

const props = defineProps<{ producto?: Producto }>()
const emit = defineEmits<{ guardado: [producto: Producto]; cerrar: [] }>()

const esNuevo = computed(() => !props.producto)
const formulario = reactive(props.producto ? formularioDesde(props.producto) : formularioVacio())
const errores = ref<ErroresDeProducto>({})
const errorGeneral = ref('')
const guardando = ref(false)
const idCategoria = useId()

// Al crear se elige cualquiera; al editar, solo las que admite ese producto.
const categorias = computed(() => {
  if (!props.producto) return CATEGORIAS
  const posibles = categoriasPosibles(props.producto.categoria)
  return CATEGORIAS.filter((c) => posibles.includes(c.categoria))
})
const categoriaFija = computed(() => categorias.value.length === 1)
const cambiaDeCategoria = computed(
  () => !!props.producto && formulario.categoria !== props.producto.categoria,
)

// Los campos de la API y su campo en el formulario (para marcar el que está mal).
const CAMPOS_DE_LA_API: Record<string, keyof ErroresDeProducto> = {
  nombre: 'nombre',
  descripcion: 'descripcion',
  categoria: 'categoria',
  precio_efectivo: 'precioEfectivo',
  precio_transferencia: 'precioTransferencia',
}

function mostrarErrorDeLaApi(error: unknown) {
  if (!(error instanceof ErrorDeApi)) {
    errorGeneral.value = 'Algo salió mal. Probá de nuevo.'
    return
  }
  if (error.codigo === 'producto_repetido') {
    errores.value = { nombre: error.message }
    return
  }
  const campos = Array.isArray(error.datos.campos) ? (error.datos.campos as string[]) : []
  const marcados = campos.map((campo) => CAMPOS_DE_LA_API[campo]).filter(Boolean)
  if (marcados.length) {
    errores.value = Object.fromEntries(marcados.map((campo) => [campo, 'Revisá este dato.']))
  } else {
    errorGeneral.value = error.message
  }
}

async function guardar() {
  errorGeneral.value = ''
  errores.value = controlarProducto(formulario)
  if (Object.keys(errores.value).length) return

  guardando.value = true
  try {
    if (props.producto) {
      const cambios = cambiosRespectoDe(props.producto, formulario)
      // Si no cambió nada, no hay nada que guardar.
      if (!Object.keys(cambios).length) return emit('cerrar')
      emit('guardado', await modificarProducto(props.producto.id, cambios))
    } else {
      emit('guardado', await crearProducto(datosNuevos(formulario)))
    }
  } catch (error) {
    mostrarErrorDeLaApi(error)
  } finally {
    guardando.value = false
  }
}
</script>

<template>
  <BaseVentana :titulo="esNuevo ? 'Nuevo producto' : 'Editar producto'" @cerrar="emit('cerrar')">
    <form class="formulario" novalidate @submit.prevent="guardar">
      <BaseAviso v-if="errorGeneral" tipo="error">{{ errorGeneral }}</BaseAviso>

      <BaseCampo
        v-model="formulario.nombre"
        etiqueta="Nombre"
        requerido
        :largo-maximo="LARGO_MAXIMO_NOMBRE"
        :error="errores.nombre"
      />
      <BaseCampo
        v-model="formulario.descripcion"
        etiqueta="Descripción (opcional)"
        :largo-maximo="LARGO_MAXIMO_DESCRIPCION"
        :error="errores.descripcion"
      />

      <div class="formulario__campo">
        <label :for="idCategoria" class="formulario__etiqueta">Categoría</label>
        <select
          :id="idCategoria"
          v-model="formulario.categoria"
          class="formulario__selector"
          :disabled="categoriaFija"
          :aria-invalid="errores.categoria ? true : undefined"
        >
          <option value="" disabled>Elegí una</option>
          <option v-for="c in categorias" :key="c.categoria" :value="c.categoria">
            {{ c.nombre }}
          </option>
        </select>
        <p v-if="errores.categoria" class="formulario__error">{{ errores.categoria }}</p>
        <p v-else-if="categoriaFija" class="formulario__nota">
          La categoría de este producto no se puede cambiar.
        </p>
      </div>

      <BaseAviso v-if="cambiaDeCategoria">
        El precio no cambia solo: revisá que sea el de la categoría nueva.
      </BaseAviso>

      <div class="formulario__precios">
        <BaseCampo
          v-model="formulario.precioEfectivo"
          etiqueta="Precio en efectivo"
          teclado="numeric"
          requerido
          :error="errores.precioEfectivo"
        />
        <BaseCampo
          v-model="formulario.precioTransferencia"
          etiqueta="Precio por transferencia"
          teclado="numeric"
          requerido
          :error="errores.precioTransferencia"
        />
      </div>

      <label v-if="!esNuevo" class="formulario__interruptor">
        <input v-model="formulario.activo" type="checkbox" />
        <span>
          <strong>Activo</strong>
          <span class="formulario__nota">
            Desactivado, no se puede vender ni aparece en la carta de los empleados.
          </span>
        </span>
      </label>

      <div class="formulario__acciones">
        <BaseBoton variante="secundario" @click="emit('cerrar')">Cancelar</BaseBoton>
        <BaseBoton tipo="submit" :cargando="guardando">
          {{ esNuevo ? 'Crear' : 'Guardar' }}
        </BaseBoton>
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

.formulario__campo {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-1);
}

.formulario__etiqueta {
  font-size: var(--tamano-chico);
  font-weight: 600;
}

.formulario__selector {
  min-height: var(--alto-tocable);
  padding: 0 var(--espacio-4);
  background: var(--crema-claro);
  border: 2px solid var(--crema-borde);
  border-radius: var(--redondeo);
}

.formulario__selector:disabled {
  opacity: 0.7;
}

.formulario__selector[aria-invalid='true'] {
  border-color: var(--rojo-fuerte);
}

.formulario__error {
  color: var(--rojo-oscuro);
  font-size: var(--tamano-chico);
}

.formulario__nota {
  display: block;
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
}

.formulario__precios {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(12rem, 1fr));
  gap: var(--espacio-4);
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
