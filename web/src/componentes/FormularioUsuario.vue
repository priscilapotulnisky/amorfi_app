<script setup lang="ts">
/**
 * Crear o editar un usuario (solo el administrador), en una ventana.
 * Al crear: nombre, nombre para entrar, rol y contraseña inicial.
 * Al editar: nombre, rol y si está activo (el nombre para entrar no cambia; la
 * contraseña se cambia aparte). Un administrador no puede sacarse el rol ni
 * desactivarse a sí mismo (así siempre queda alguien que administre).
 */
import { computed, reactive, ref } from 'vue'

import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseCampo from '@/componentes/BaseCampo.vue'
import BaseSelector from '@/componentes/BaseSelector.vue'
import BaseVentana from '@/componentes/BaseVentana.vue'
import { useSesion, type Rol } from '@/almacenes/sesion'
import { ErrorDeApi } from '@/servicios/api'
import { crearUsuario, modificarUsuario, type UsuarioDetalle } from '@/servicios/usuarios'
import {
  cambiosDeUsuario,
  errorDeContrasena,
  errorDeNombre,
  errorDeNombreDeUsuario,
  LARGO_MAXIMO_CONTRASENA,
  LARGO_MAXIMO_NOMBRE,
  LARGO_MAXIMO_NOMBRE_USUARIO,
  ROLES,
} from '@/utilidades/usuarios'

const props = defineProps<{ usuario?: UsuarioDetalle }>()
const emit = defineEmits<{ guardado: [usuario: UsuarioDetalle]; cerrar: [] }>()

const sesion = useSesion()
const esNuevo = computed(() => !props.usuario)
const esUnoMismo = computed(() => props.usuario?.id === sesion.usuario?.id)

const formulario = reactive({
  nombre: props.usuario?.nombre ?? '',
  nombreUsuario: props.usuario?.nombre_usuario ?? '',
  rol: (props.usuario?.rol ?? 'empleado') as Rol,
  activo: props.usuario?.activo ?? true,
  contrasena: '',
})
const mostrarContrasena = ref(false)
const errores = ref<{ nombre?: string; nombreUsuario?: string; contrasena?: string }>({})
const errorGeneral = ref('')
const guardando = ref(false)

function controlar() {
  const nuevos = {
    nombre: errorDeNombre(formulario.nombre),
    ...(esNuevo.value && {
      nombreUsuario: errorDeNombreDeUsuario(formulario.nombreUsuario),
      contrasena: errorDeContrasena(formulario.contrasena),
    }),
  }
  errores.value = nuevos
  return Object.values(nuevos).every((error) => !error)
}

async function guardar() {
  errorGeneral.value = ''
  if (!controlar()) return

  guardando.value = true
  try {
    if (props.usuario) {
      const cambios = cambiosDeUsuario(props.usuario, formulario)
      // Si no cambió nada, no hay nada que guardar.
      if (!Object.keys(cambios).length) return emit('cerrar')
      emit('guardado', await modificarUsuario(props.usuario.id, cambios))
    } else {
      emit(
        'guardado',
        await crearUsuario({
          nombre: formulario.nombre.trim(),
          nombre_usuario: formulario.nombreUsuario.trim(),
          rol: formulario.rol,
          contrasena: formulario.contrasena,
        }),
      )
    }
  } catch (e) {
    if (e instanceof ErrorDeApi && e.codigo === 'nombre_usuario_en_uso') {
      errores.value = { nombreUsuario: e.message }
    } else {
      errorGeneral.value = e instanceof ErrorDeApi ? e.message : 'No se pudo guardar el usuario.'
    }
  } finally {
    guardando.value = false
  }
}
</script>

<template>
  <BaseVentana :titulo="esNuevo ? 'Nuevo usuario' : 'Editar usuario'" @cerrar="emit('cerrar')">
    <form class="formulario" novalidate @submit.prevent="guardar">
      <BaseAviso v-if="errorGeneral" tipo="error">{{ errorGeneral }}</BaseAviso>

      <BaseCampo
        v-model="formulario.nombre"
        etiqueta="Nombre (ej.: Ana Pérez)"
        requerido
        :largo-maximo="LARGO_MAXIMO_NOMBRE"
        :error="errores.nombre"
      />

      <BaseCampo
        v-if="esNuevo"
        v-model="formulario.nombreUsuario"
        etiqueta="Usuario para entrar (ej.: ana)"
        requerido
        autocompletar="off"
        :largo-maximo="LARGO_MAXIMO_NOMBRE_USUARIO"
        :error="errores.nombreUsuario"
      />
      <p v-else class="formulario__nota">
        Entra como <strong>{{ usuario?.nombre_usuario }}</strong> (no se puede cambiar).
      </p>

      <BaseSelector
        v-model="formulario.rol"
        etiqueta="Rol"
        :opciones="ROLES"
        :deshabilitado="esUnoMismo"
      />

      <template v-if="esNuevo">
        <BaseCampo
          v-model="formulario.contrasena"
          etiqueta="Contraseña inicial"
          :tipo="mostrarContrasena ? 'text' : 'password'"
          autocompletar="new-password"
          requerido
          :largo-maximo="LARGO_MAXIMO_CONTRASENA"
          :error="errores.contrasena"
        />
        <label class="formulario__casilla">
          <input v-model="mostrarContrasena" type="checkbox" />
          Mostrar la contraseña
        </label>
      </template>

      <label v-else class="formulario__casilla">
        <input v-model="formulario.activo" type="checkbox" :disabled="esUnoMismo" />
        <span>
          <strong>Activo</strong>
          <span class="formulario__nota">Desactivado, no puede entrar a la app.</span>
        </span>
      </label>

      <p v-if="esUnoMismo" class="formulario__nota">
        Sos vos: no podés sacarte el rol de administrador ni desactivarte.
      </p>

      <div class="formulario__acciones">
        <BaseBoton variante="secundario" @click="emit('cerrar')">Cancelar</BaseBoton>
        <BaseBoton tipo="submit" :cargando="guardando">{{
          esNuevo ? 'Crear' : 'Guardar'
        }}</BaseBoton>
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

.formulario__casilla {
  display: flex;
  align-items: flex-start;
  gap: var(--espacio-3);
  cursor: pointer;
}

.formulario__casilla input {
  width: 1.25rem;
  height: 1.25rem;
  margin: 0.125rem 0 0;
  accent-color: var(--rojo-fuerte);
}

.formulario__acciones {
  display: flex;
  justify-content: flex-end;
  gap: var(--espacio-3);
}
</style>
