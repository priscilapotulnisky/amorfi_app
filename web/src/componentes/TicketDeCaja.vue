<script setup lang="ts">
/**
 * El resumen de una caja para la impresora de tickets (rollo de 80 mm, como la comanda).
 * Un bloque por medio (en 72 mm dos columnas de montos quedan apretadas): inicial, ventas,
 * ingresos (si hubo), gastos y lo que había al cerrar (o lo que debería haber, si sigue
 * abierta). Abajo, lo vendido y los gastos e ingresos vigentes. Solo se ve al imprimir.
 */
import { computed } from 'vue'

import type { Caja, Gasto } from '@/servicios/caja'
import { formatearFechaYHora, formatearHora, formatearPrecio } from '@/utilidades/formato'

const props = defineProps<{ caja: Caja }>()

const MEDIO_CORTO = { efectivo: 'Ef.', transferencia: 'MP' } as const

interface Fila {
  texto: string
  monto: number
  total?: boolean
}

const bloques = computed(() => {
  const { caja } = props
  const final = caja.abierta ? 'Debería haber' : 'Había'
  const bloque = (
    titulo: string,
    inicial: number,
    ventas: number,
    ingresos: number,
    gastos: number,
    esperado: number,
  ) => {
    const filas: Fila[] = [
      { texto: 'Inicial', monto: inicial },
      { texto: '+ Ventas', monto: ventas },
    ]
    if (caja.ingresos_efectivo || caja.ingresos_transferencia) {
      filas.push({ texto: '+ Ingresos', monto: ingresos })
    }
    filas.push({ texto: '− Gastos', monto: gastos }, { texto: final, monto: esperado, total: true })
    return { titulo, filas }
  }
  return [
    bloque(
      'EFECTIVO',
      caja.efectivo_inicial,
      caja.ventas_efectivo,
      caja.ingresos_efectivo,
      caja.gastos_efectivo,
      caja.efectivo_esperado,
    ),
    bloque(
      'MERCADO PAGO',
      caja.transferencia_inicial,
      caja.ventas_transferencia + caja.ventas_credito,
      caja.ingresos_transferencia,
      caja.gastos_transferencia,
      caja.transferencia_esperada,
    ),
  ]
})

const vigentes = (lista: Gasto[]) => lista.filter((m) => !m.anulado)
const gastos = computed(() => vigentes(props.caja.gastos))
const ingresos = computed(() => vigentes(props.caja.ingresos))
</script>

<template>
  <article class="ticket">
    <h1 class="ticket__titulo">{{ caja.abierta ? 'CAJA ABIERTA' : 'CIERRE DE CAJA' }}</h1>
    <p class="ticket__dato">
      {{ formatearFechaYHora(caja.abierta_en)
      }}<template v-if="caja.cerrada_en"> a {{ formatearHora(caja.cerrada_en) }}</template>
    </p>

    <table v-for="bloque in bloques" :key="bloque.titulo" class="ticket__bloque">
      <tbody>
        <tr>
          <th colspan="2" class="ticket__subtitulo">{{ bloque.titulo }}</th>
        </tr>
        <tr
          v-for="fila in bloque.filas"
          :key="fila.texto"
          :class="{ 'ticket__fila--total': fila.total }"
        >
          <td>{{ fila.texto }}</td>
          <td class="ticket__monto">{{ formatearPrecio(fila.monto) }}</td>
        </tr>
      </tbody>
    </table>
    <p v-if="caja.ventas_credito" class="ticket__aclaracion">
      Mercado Pago incluye {{ formatearPrecio(caja.ventas_credito) }} con crédito.
    </p>

    <p class="ticket__ventas">
      {{ caja.cantidad_de_ventas }} {{ caja.cantidad_de_ventas === 1 ? 'venta' : 'ventas' }} ·
      vendido {{ formatearPrecio(caja.total_vendido) }}
    </p>

    <table v-if="gastos.length || ingresos.length" class="ticket__bloque">
      <tbody v-if="gastos.length">
        <tr>
          <th colspan="2" class="ticket__subtitulo">GASTOS</th>
        </tr>
        <tr v-for="gasto in gastos" :key="gasto.id">
          <td>{{ gasto.descripcion }} ({{ MEDIO_CORTO[gasto.medio] }})</td>
          <td class="ticket__monto">{{ formatearPrecio(gasto.monto) }}</td>
        </tr>
      </tbody>
      <tbody v-if="ingresos.length">
        <tr>
          <th colspan="2" class="ticket__subtitulo">INGRESOS</th>
        </tr>
        <tr v-for="ingreso in ingresos" :key="ingreso.id">
          <td>{{ ingreso.descripcion }} ({{ MEDIO_CORTO[ingreso.medio] }})</td>
          <td class="ticket__monto">{{ formatearPrecio(ingreso.monto) }}</td>
        </tr>
      </tbody>
    </table>
  </article>
</template>

<style scoped>
.ticket {
  width: 72mm;
  padding: 2mm 0 6mm; /* abajo, un poco de aire antes del corte */
  color: black;
  font-family: Arial, Helvetica, sans-serif;
  font-size: 11pt;
  font-weight: 700;
  line-height: 1.25;
}

.ticket__titulo {
  margin: 0;
  font-size: 17pt;
  text-align: center;
}

.ticket__dato {
  margin: 0;
  text-align: center;
}

.ticket__bloque {
  width: 100%;
  margin-top: 2mm;
  padding-top: 1mm;
  border-top: 1px dashed black;
  border-collapse: collapse;
}

.ticket__bloque td {
  padding: 0.5mm 0;
  vertical-align: top;
}

.ticket__subtitulo {
  padding: 1mm 0 0.5mm;
  text-align: left;
  text-decoration: underline;
}

.ticket__monto {
  padding-left: 2mm;
  text-align: right;
  white-space: nowrap;
}

.ticket__fila--total td {
  border-top: 1px solid black;
  font-size: 13pt;
}

.ticket__aclaracion {
  margin: 1mm 0 0;
  font-size: 9pt;
}

.ticket__ventas {
  margin: 2mm 0 0;
  padding-top: 1mm;
  border-top: 1px dashed black;
  text-align: center;
}
</style>
