<script setup lang="ts">
import logo from '@/assets/logo-amorfi.png'
</script>

<template>
  <!--
    La imagen original mide 1220 x 1204, con la palabra en una franja del medio y un
    borde finito en el costado derecho. Se muestra solo un recorte de 980 x 260 alrededor
    de la palabra (de x=120 a 1100 y de y=472 a 732): la caja tiene esa proporción y la
    imagen se agranda y se corre adentro. Los porcentajes son sobre el ancho del recorte.
  -->
  <div class="logo" role="img" aria-label="Amorfi">
    <img class="logo__imagen" :src="logo" alt="" />
  </div>
</template>

<style scoped>
.logo {
  overflow: hidden;
  aspect-ratio: 980 / 260;
}

.logo__imagen {
  width: calc(1220 / 980 * 100%);
  max-width: none;
  margin-left: calc(-120 / 980 * 100%);
  margin-top: calc(-472 / 980 * 100%);
}
</style>
