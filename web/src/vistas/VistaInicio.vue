<script setup lang="ts">
/*
  Pantalla de inicio (provisoria): confirma que se entró y permite salir.
  Las pantallas reales (vender, stock, caja...) llegan en las próximas etapas.
*/
import { ref } from 'vue'
import { useRouter } from 'vue-router'

import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseTarjeta from '@/componentes/BaseTarjeta.vue'
import LogoAmorfi from '@/componentes/LogoAmorfi.vue'
import { useSesion } from '@/almacenes/sesion'

const sesion = useSesion()
const router = useRouter()
const saliendo = ref(false)

async function salir() {
  saliendo.value = true
  try {
    await sesion.salir()
  } finally {
    saliendo.value = false
    await router.push({ name: 'login' })
  }
}
</script>

<template>
  <main class="inicio">
    <LogoAmorfi class="inicio__logo" />
    <BaseTarjeta :titulo="`Hola, ${sesion.usuario?.nombre}`">
      <p>
        Entraste como <strong>{{ sesion.esAdministrador ? 'administrador' : 'empleado' }}</strong>.
      </p>
      <p class="inicio__nota">
        Las pantallas de vender, stock y caja llegan en las próximas etapas.
      </p>
      <BaseBoton variante="secundario" bloque :cargando="saliendo" @click="salir">Salir</BaseBoton>
    </BaseTarjeta>
  </main>
</template>

<style scoped>
.inicio {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-5);
  max-width: 24rem;
  margin: 0 auto;
  padding: var(--espacio-6) var(--espacio-4);
}

.inicio__logo {
  max-width: 14rem;
  margin: 0 auto;
}

.inicio__nota {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
}
</style>
