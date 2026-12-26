<script setup lang="ts">
/*
  Los usuarios de la app (solo el administrador): crearlos, cambiarles el nombre o el
  rol, desactivarlos y ponerles una contraseña nueva. No se borran: se desactivan.
*/
import { onMounted, ref } from 'vue'

import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import FormularioUsuario from '@/componentes/FormularioUsuario.vue'
import VentanaContrasena from '@/componentes/VentanaContrasena.vue'
import { useSesion } from '@/almacenes/sesion'
import { ErrorDeApi } from '@/servicios/api'
import { listarUsuarios, type UsuarioDetalle } from '@/servicios/usuarios'

const sesion = useSesion()
const usuarios = ref<UsuarioDetalle[]>([])
const cargando = ref(true)
const error = ref('')
const exito = ref('')
// Las ventanas: el formulario (nuevo o para editar uno) y la de la contraseña.
const formulario = ref<{ usuario?: UsuarioDetalle } | null>(null)
const contrasenaDe = ref<UsuarioDetalle | null>(null)

const TEXTO_DEL_ROL = { administrador: 'Administrador', empleado: 'Empleado' } as const

function alGuardar(guardado: UsuarioDetalle) {
  const indice = usuarios.value.findIndex((u) => u.id === guardado.id)
  if (indice === -1) usuarios.value.push(guardado)
  else usuarios.value[indice] = guardado
  exito.value = indice === -1 ? `Se creó el usuario ${guardado.nombre_usuario}.` : ''
  formulario.value = null
}

function alCambiarContrasena() {
  exito.value = `Se cambió la contraseña de ${contrasenaDe.value?.nombre}.`
  contrasenaDe.value = null
}

async function cargar() {
  cargando.value = true
  error.value = ''
  try {
    usuarios.value = await listarUsuarios()
  } catch (e) {
    error.value = e instanceof ErrorDeApi ? e.message : 'No se pudieron cargar los usuarios.'
  } finally {
    cargando.value = false
  }
}

onMounted(cargar)
</script>

<template>
  <div class="usuarios">
    <div class="usuarios__encabezado">
      <h1 class="usuarios__titulo">Usuarios</h1>
      <BaseBoton v-if="!cargando && !error" @click="formulario = {}">Nuevo usuario</BaseBoton>
    </div>

    <BaseAviso v-if="exito" tipo="exito">{{ exito }}</BaseAviso>

    <p v-if="cargando" class="usuarios__estado" role="status">Cargando los usuarios…</p>

    <div v-else-if="error" class="usuarios__error">
      <BaseAviso tipo="error">{{ error }}</BaseAviso>
      <BaseBoton variante="secundario" @click="cargar">Reintentar</BaseBoton>
    </div>

    <ul v-else class="usuarios__lista">
      <li
        v-for="usuario in usuarios"
        :key="usuario.id"
        class="usuario"
        :class="{ 'usuario--inactivo': !usuario.activo }"
      >
        <span class="usuario__texto">
          <span class="usuario__nombre">
            {{ usuario.nombre }}
            <span v-if="usuario.id === sesion.usuario?.id" class="usuario__etiqueta">Vos</span>
            <span v-if="!usuario.activo" class="usuario__etiqueta">Desactivado</span>
          </span>
          <span class="usuario__datos">
            {{ usuario.nombre_usuario }} · {{ TEXTO_DEL_ROL[usuario.rol] }}
          </span>
        </span>
        <span class="usuario__acciones">
          <button
            type="button"
            class="usuario__boton"
            :aria-label="`Editar ${usuario.nombre}`"
            @click="formulario = { usuario }"
          >
            Editar
          </button>
          <button
            type="button"
            class="usuario__boton"
            :aria-label="`Cambiar la contraseña de ${usuario.nombre}`"
            @click="contrasenaDe = usuario"
          >
            Contraseña
          </button>
        </span>
      </li>
    </ul>

    <FormularioUsuario
      v-if="formulario"
      :usuario="formulario.usuario"
      @guardado="alGuardar"
      @cerrar="formulario = null"
    />
    <VentanaContrasena
      v-if="contrasenaDe"
      :usuario="contrasenaDe"
      @cambiada="alCambiarContrasena"
      @cerrar="contrasenaDe = null"
    />
  </div>
</template>

<style scoped>
.usuarios {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-5);
  max-width: 40rem;
}

.usuarios__encabezado {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--espacio-3);
}

.usuarios__titulo {
  font-size: var(--tamano-titulo);
}

.usuarios__estado {
  color: var(--texto-suave);
}

.usuarios__error {
  display: flex;
  flex-direction: column;
  align-items: flex-start;
  gap: var(--espacio-3);
}

.usuarios__lista {
  margin: 0;
  padding: 0;
  overflow: hidden;
  background: var(--crema-claro);
  border-radius: var(--redondeo-grande);
  box-shadow: var(--sombra);
  list-style: none;
}

.usuario {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: var(--espacio-3);
  padding: var(--espacio-3) var(--espacio-4);
}

.usuario + .usuario {
  border-top: 1px solid var(--crema-borde);
}

.usuario__texto {
  display: flex;
  flex-direction: column;
  min-width: 0;
}

.usuario__nombre {
  font-weight: 600;
}

.usuario__datos {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
}

.usuario__etiqueta {
  margin-left: var(--espacio-2);
  padding: 0 var(--espacio-2);
  background: var(--crema-borde);
  border-radius: 999px;
  font-size: 0.75rem;
  font-weight: 600;
}

.usuario--inactivo .usuario__texto {
  opacity: 0.55;
}

.usuario__acciones {
  display: flex;
  gap: var(--espacio-2);
}

.usuario__boton {
  min-height: 2.5rem;
  padding: 0 var(--espacio-3);
  background: none;
  border: 2px solid var(--crema-borde);
  border-radius: var(--redondeo);
  font-size: var(--tamano-chico);
  font-weight: 600;
  cursor: pointer;
}

.usuario__boton:hover {
  border-color: var(--texto-suave);
}
</style>
