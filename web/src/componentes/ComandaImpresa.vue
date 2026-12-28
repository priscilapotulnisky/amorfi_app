<script setup lang="ts">
/**
 * La comanda para la cocina, con el ancho de un rollo de 80 mm (se imprime en unos 72 mm).
 * Letra grande y negrita: las impresoras térmicas imprimen mejor así y se lee de lejos.
 * Solo se ve al imprimir (ver base.css).
 */
import type { Comanda } from '@/utilidades/comanda'
import { formatearFechaYHora } from '@/utilidades/formato'

defineProps<{ comanda: Comanda }>()
</script>

<template>
  <article class="comanda">
    <h1 class="comanda__titulo">{{ comanda.titulo }}</h1>
    <p class="comanda__dato">{{ formatearFechaYHora(comanda.momento) }}</p>
    <p v-if="comanda.cliente" class="comanda__dato comanda__cliente">
      Cliente: {{ comanda.cliente }}
    </p>

    <table class="comanda__renglones">
      <tbody v-for="grupo in comanda.grupos" :key="grupo.titulo">
        <tr>
          <th colspan="2" class="comanda__grupo">{{ grupo.titulo }}</th>
        </tr>
        <tr v-for="(renglon, indice) in grupo.renglones" :key="indice">
          <td class="comanda__cantidad">{{ renglon.cantidad }}</td>
          <td>{{ renglon.nombre }}</td>
        </tr>
      </tbody>
    </table>

    <p v-if="comanda.nota" class="comanda__nota">Nota: {{ comanda.nota }}</p>
  </article>
</template>

<style scoped>
.comanda {
  width: 72mm;
  padding: 2mm 0 6mm; /* abajo, un poco de aire antes del corte */
  color: black;
  font-family: Arial, Helvetica, sans-serif;
  font-size: 13pt;
  font-weight: 700;
  line-height: 1.25;
}

.comanda__titulo {
  margin: 0;
  font-size: 20pt;
  text-align: center;
}

.comanda__dato {
  margin: 0;
  text-align: center;
}

.comanda__cliente {
  font-size: 15pt;
}

.comanda__renglones {
  width: 100%;
  margin: 2mm 0;
  padding: 2mm 0;
  border-top: 1px dashed black;
  border-bottom: 1px dashed black;
  border-collapse: collapse;
}

.comanda__renglones td {
  padding: 1mm 0;
  vertical-align: top;
}

.comanda__grupo {
  padding: 2mm 0 0.5mm;
  font-size: 11pt;
  text-align: left;
  text-decoration: underline;
}

.comanda__cantidad {
  width: 9mm;
  font-size: 15pt;
}

.comanda__nota {
  margin: 0;
}
</style>
