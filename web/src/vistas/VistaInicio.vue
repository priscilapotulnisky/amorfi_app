<script setup lang="ts">
/*
  Pantalla de inicio (provisoria): un saludo.
  Cuando estén las pantallas de vender y de caja, acá va el resumen del día.
*/
import BaseTarjeta from '@/componentes/BaseTarjeta.vue'
import { useSesion } from '@/almacenes/sesion'

const sesion = useSesion()
</script>

<template>
  <div class="inicio">
    <h1>Hola, {{ sesion.usuario?.nombre }}</h1>
    <BaseTarjeta>
      <p>
        Entraste como <strong>{{ sesion.esAdministrador ? 'administrador' : 'empleado' }}</strong>.
      </p>
      <p class="inicio__nota">
        Las pantallas de vender, stock y caja se van sumando al menú en las próximas etapas.
      </p>
    </BaseTarjeta>
  </div>
</template>

<style scoped>
.inicio {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-5);
  max-width: 40rem;
}

.inicio h1 {
  font-size: var(--tamano-titulo);
}

.inicio__nota {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
}
</style>
