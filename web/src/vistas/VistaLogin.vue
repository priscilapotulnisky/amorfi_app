<script setup lang="ts">
/*
  Pantalla para entrar a la app.
  Por ahora solo el diseño y los controles de los campos: la conexión con la API
  (entrar de verdad) llega en el próximo paso.
*/
import { reactive, ref } from 'vue'

import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseCampo from '@/componentes/BaseCampo.vue'
import LogoAmorfi from '@/componentes/LogoAmorfi.vue'

const datos = reactive({ usuario: '', contrasena: '' })
const errores = reactive({ usuario: '', contrasena: '' })
const aviso = ref('')

function controlar(): boolean {
  errores.usuario = datos.usuario.trim() ? '' : 'Escribí tu usuario.'
  errores.contrasena = datos.contrasena ? '' : 'Escribí tu contraseña.'
  return !errores.usuario && !errores.contrasena
}

function entrar() {
  aviso.value = ''
  if (!controlar()) return
  // Provisorio: en el próximo paso, acá se le pide la sesión a la API.
  aviso.value = 'Todavía no está conectado con la API: llega en el próximo paso.'
}
</script>

<template>
  <main class="login">
    <div class="login__contenido">
      <header class="login__encabezado">
        <LogoAmorfi class="login__logo" />
        <p class="login__bajada">Ventas, stock y caja</p>
      </header>

      <form class="login__tarjeta" novalidate @submit.prevent="entrar">
        <h1 class="login__titulo">Entrar</h1>

        <BaseAviso v-if="aviso" tipo="info">{{ aviso }}</BaseAviso>

        <BaseCampo
          v-model="datos.usuario"
          etiqueta="Usuario"
          autocompletar="username"
          requerido
          :error="errores.usuario"
        />
        <BaseCampo
          v-model="datos.contrasena"
          etiqueta="Contraseña"
          tipo="password"
          autocompletar="current-password"
          requerido
          :error="errores.contrasena"
        />

        <BaseBoton tipo="submit" bloque>Entrar</BaseBoton>
      </form>

      <p class="login__ayuda">
        ¿Te olvidaste la contraseña? Pedile a un administrador que te ponga una nueva.
      </p>
    </div>
  </main>
</template>

<style scoped>
.login {
  display: grid;
  place-items: center;
  min-height: 100vh;
  min-height: 100dvh; /* en el celular, sin contar las barras del navegador */
  padding: var(--espacio-5) var(--espacio-4);
}

.login__contenido {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-5);
  width: 100%;
  max-width: 24rem;
}

.login__encabezado {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: var(--espacio-2);
}

.login__logo {
  width: 100%;
  max-width: 18rem;
}

.login__bajada {
  color: var(--texto-suave);
  font-weight: 600;
  letter-spacing: 0.02em;
}

.login__tarjeta {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-4);
  padding: var(--espacio-6) var(--espacio-5);
  background: var(--crema-claro);
  border-radius: var(--redondeo-grande);
  box-shadow: var(--sombra);
}

.login__titulo {
  font-size: var(--tamano-titulo);
}

.login__ayuda {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
  text-align: center;
}
</style>
