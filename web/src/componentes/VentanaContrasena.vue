<script setup lang="ts">
/**
 * Ponerle una contraseña nueva a un usuario (solo el administrador). La API, además,
 * cierra las sesiones que tenga abiertas: va a tener que entrar con la nueva.
 */
import { ref } from 'vue'

import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseCampo from '@/componentes/BaseCampo.vue'
import BaseVentana from '@/componentes/BaseVentana.vue'
import { ErrorDeApi } from '@/servicios/api'
import { cambiarContrasena, type UsuarioDetalle } from '@/servicios/usuarios'
import { errorDeContrasena, LARGO_MAXIMO_CONTRASENA } from '@/utilidades/usuarios'

const props = defineProps<{ usuario: UsuarioDetalle }>()
const emit = defineEmits<{ cambiada: []; cerrar: [] }>()

const contrasena = ref('')
const mostrar = ref(false)
const errorDelCampo = ref<string>()
const errorGeneral = ref('')
const guardando = ref(false)

async function guardar() {
  errorGeneral.value = ''
  errorDelCampo.value = errorDeContrasena(contrasena.value)
  if (errorDelCampo.value) return

  guardando.value = true
  try {
    await cambiarContrasena(props.usuario.id, contrasena.value)
    emit('cambiada')
  } catch (e) {
    errorGeneral.value = e instanceof ErrorDeApi ? e.message : 'No se pudo cambiar la contraseña.'
  } finally {
    guardando.value = false
  }
}
</script>

<template>
  <BaseVentana :titulo="`Contraseña de ${usuario.nombre}`" @cerrar="emit('cerrar')">
    <form class="formulario" novalidate @submit.prevent="guardar">
      <BaseAviso v-if="errorGeneral" tipo="error">{{ errorGeneral }}</BaseAviso>

      <BaseCampo
        v-model="contrasena"
        etiqueta="Contraseña nueva"
        :tipo="mostrar ? 'text' : 'password'"
        autocompletar="new-password"
        requerido
        :largo-maximo="LARGO_MAXIMO_CONTRASENA"
        :error="errorDelCampo"
      />
      <label class="formulario__casilla">
        <input v-model="mostrar" type="checkbox" />
        Mostrar la contraseña
      </label>
      <p class="formulario__nota">
        Si tiene la sesión abierta en algún lado, se le cierra: va a tener que entrar con la nueva.
      </p>

      <div class="formulario__acciones">
        <BaseBoton variante="secundario" @click="emit('cerrar')">Cancelar</BaseBoton>
        <BaseBoton tipo="submit" :cargando="guardando">Cambiar contraseña</BaseBoton>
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

.formulario__casilla {
  display: flex;
  align-items: center;
  gap: var(--espacio-2);
  cursor: pointer;
}

.formulario__casilla input {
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
