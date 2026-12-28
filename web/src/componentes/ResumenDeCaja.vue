<script setup lang="ts">
/**
 * Los números de una caja, en cada medio: con cuánto arrancó, cuánto se vendió, cuánto
 * entró sin ser venta (ingresos, solo si hubo), cuánto se gastó y cuánto debería haber.
 * Sirve para la caja abierta y para las ya cerradas.
 * Lo cobrado con crédito entra a Mercado Pago: va sumado ahí, y abajo se aclara cuánto fue.
 */
import { computed } from 'vue'

import type { Caja } from '@/servicios/caja'
import { formatearPrecio } from '@/utilidades/formato'

const props = defineProps<{ caja: Caja }>()

interface Fila {
  nombre: string
  efectivo: number
  transferencia: number
  signo?: '+' | '−'
}

const filas = computed(() => {
  const { caja } = props
  const lista: Fila[] = [
    {
      nombre: 'Inicial',
      efectivo: caja.efectivo_inicial,
      transferencia: caja.transferencia_inicial,
    },
    {
      nombre: 'Ventas',
      efectivo: caja.ventas_efectivo,
      transferencia: caja.ventas_transferencia + caja.ventas_credito,
      signo: '+',
    },
  ]
  // Los ingresos (plata que entra sin ser venta) aparecen solo si hubo alguno.
  if (caja.ingresos_efectivo || caja.ingresos_transferencia) {
    lista.push({
      nombre: 'Ingresos',
      efectivo: caja.ingresos_efectivo,
      transferencia: caja.ingresos_transferencia,
      signo: '+',
    })
  }
  lista.push({
    nombre: 'Gastos',
    efectivo: caja.gastos_efectivo,
    transferencia: caja.gastos_transferencia,
    signo: '−',
  })
  return lista
})
</script>

<template>
  <div class="resumen">
    <table class="resumen__tabla">
      <caption class="resumen__oculto">
        Números de la caja
      </caption>
      <thead>
        <tr>
          <th scope="col"><span class="resumen__oculto">Concepto</span></th>
          <th scope="col">Efectivo</th>
          <th scope="col">Mercado Pago</th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="fila in filas" :key="fila.nombre">
          <th scope="row">{{ fila.nombre }}</th>
          <td>{{ fila.signo ?? '' }} {{ formatearPrecio(fila.efectivo) }}</td>
          <td>{{ fila.signo ?? '' }} {{ formatearPrecio(fila.transferencia) }}</td>
        </tr>
      </tbody>
      <tfoot>
        <tr>
          <th scope="row">{{ caja.abierta ? 'Debería haber' : 'Al cerrar había' }}</th>
          <td>{{ formatearPrecio(caja.efectivo_esperado) }}</td>
          <td>{{ formatearPrecio(caja.transferencia_esperada) }}</td>
        </tr>
      </tfoot>
    </table>

    <p v-if="caja.ventas_credito" class="resumen__credito">
      Mercado Pago incluye <strong>{{ formatearPrecio(caja.ventas_credito) }}</strong> cobrados con
      crédito.
    </p>

    <p class="resumen__ventas">
      {{ caja.cantidad_de_ventas }} {{ caja.cantidad_de_ventas === 1 ? 'venta' : 'ventas' }} · total
      vendido <strong>{{ formatearPrecio(caja.total_vendido) }}</strong>
    </p>
  </div>
</template>

<style scoped>
.resumen {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-3);
}

.resumen__tabla {
  width: 100%;
  border-collapse: collapse;
  font-variant-numeric: tabular-nums;
}

.resumen__tabla th,
.resumen__tabla td {
  padding: var(--espacio-2) var(--espacio-2);
  text-align: right;
  white-space: nowrap;
}

.resumen__tabla th[scope='row'] {
  font-weight: 600;
  text-align: left;
}

.resumen__tabla thead th {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
  font-weight: 600;
}

.resumen__tabla tbody tr + tr {
  border-top: 1px solid var(--crema-borde);
}

.resumen__tabla tfoot tr {
  border-top: 2px solid var(--texto);
  font-size: var(--tamano-grande);
  font-weight: 700;
}

.resumen__ventas,
.resumen__credito {
  color: var(--texto-suave);
}

.resumen__credito {
  font-size: var(--tamano-chico);
}

.resumen__oculto {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip-path: inset(50%);
}
</style>
