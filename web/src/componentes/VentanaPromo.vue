<script setup lang="ts">
/**
 * Sumar una promo al pedido: cada pizza a la piedra o al molde y los gustos de las
 * empanadas. No "aplica" la promo: suma lo que lleva, y la API la detecta sola al calcular
 * el total (si hay una combinación más barata, se cobra esa).
 */
import { computed, reactive } from 'vue'

import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseVentana from '@/componentes/BaseVentana.vue'
import { usePedido } from '@/almacenes/pedido'
import type { FormaDePizza } from '@/servicios/ventas'
import { FORMAS } from '@/utilidades/carta'
import {
  elegidasDe,
  eleccionCompleta,
  loQueFalta,
  loQueSeSuma,
  nombreDePizza,
  precioDePromo,
  type EleccionDePromo,
  type GustosDeLaPromo,
  type PromoParaElegir,
} from '@/utilidades/elegirPromo'
import { formatearPrecio } from '@/utilidades/formato'

const props = defineProps<{ armada: PromoParaElegir }>()
const emit = defineEmits<{ cerrar: [] }>()

const MEDIOS = { efectivo: 'efectivo', transferencia: 'transferencia', credito: 'crédito' }

const pedido = usePedido()
const eleccion = reactive<EleccionDePromo>({ formas: {}, gustos: {} })

const precio = computed(() => precioDePromo(props.armada.promo, pedido.medio))
const falta = computed(() => loQueFalta(props.armada, eleccion))
const completa = computed(() => eleccionCompleta(props.armada, eleccion))

/** "Falta elegir: la forma de 1 pizza y 4 empanadas." (o nada si está completa). */
const textoDeLoQueFalta = computed(() => {
  const partes = []
  const { formas, empanadas } = falta.value
  if (formas) partes.push(`la forma de ${formas} ${formas === 1 ? 'pizza' : 'pizzas'}`)
  if (empanadas) partes.push(`${empanadas} ${empanadas === 1 ? 'empanada' : 'empanadas'}`)
  return partes.length ? `Falta elegir: ${partes.join(' y ')}.` : ''
})

function todasA(forma: FormaDePizza) {
  for (const pizza of props.armada.pizzas) eleccion.formas[pizza.clave] = forma
}

function cambiarGusto(grupo: GustosDeLaPromo, productoId: number, cambio: 1 | -1) {
  const actual = eleccion.gustos[productoId] ?? 0
  if (cambio === 1 && elegidasDe(grupo, eleccion) >= grupo.cantidad) return
  eleccion.gustos[productoId] = Math.max(actual + cambio, 0)
}

function agregar() {
  if (!completa.value) return
  for (const { producto, forma, cantidad } of loQueSeSuma(props.armada, eleccion)) {
    for (let i = 0; i < cantidad; i++) pedido.sumar(producto, forma)
  }
  emit('cerrar')
}
</script>

<template>
  <BaseVentana :titulo="armada.promo.nombre" @cerrar="emit('cerrar')">
    <form class="promo" novalidate @submit.prevent="agregar">
      <p class="promo__precio">
        <template v-if="precio !== null">
          {{ formatearPrecio(precio) }}
          <span class="promo__nota">con precios de {{ MEDIOS[pedido.medio] }}</span>
        </template>
        <span v-else class="promo__nota">
          Con precios de {{ MEDIOS[pedido.medio] }} no vale: se cobra suelto.
        </span>
      </p>

      <fieldset v-if="armada.pizzas.length" class="grupo">
        <legend class="grupo__titulo">Pizzas</legend>
        <div v-if="armada.pizzas.length > 1" class="grupo__atajos">
          <button type="button" class="atajo" @click="todasA('piedra')">Todas a la piedra</button>
          <button type="button" class="atajo" @click="todasA('molde')">Todas al molde</button>
        </div>
        <div v-for="pizza in armada.pizzas" :key="pizza.clave" class="pizza">
          <span class="pizza__nombre">{{ nombreDePizza(pizza) }}</span>
          <div class="formas" role="radiogroup" :aria-label="nombreDePizza(pizza)">
            <label v-for="opcion in FORMAS" :key="opcion.forma" class="formas__opcion">
              <input
                v-model="eleccion.formas[pizza.clave]"
                type="radio"
                :name="`forma-${pizza.clave}`"
                :value="opcion.forma"
              />
              <span>{{ opcion.texto }}</span>
            </label>
          </div>
        </div>
      </fieldset>

      <fieldset v-for="grupo in armada.gustos" :key="grupo.categoria" class="grupo">
        <legend class="grupo__titulo">
          Empanadas
          <span class="promo__nota" role="status">
            {{
              elegidasDe(grupo, eleccion) === grupo.cantidad
                ? `Listas las ${grupo.cantidad}`
                : `Faltan ${grupo.cantidad - elegidasDe(grupo, eleccion)} de ${grupo.cantidad}`
            }}
          </span>
        </legend>
        <div v-for="gusto in grupo.opciones" :key="gusto.id" class="gusto">
          <span>{{ gusto.nombre }}</span>
          <div class="gusto__contador">
            <button
              type="button"
              class="gusto__boton"
              :aria-label="`Restar ${gusto.nombre}`"
              :disabled="!eleccion.gustos[gusto.id]"
              @click="cambiarGusto(grupo, gusto.id, -1)"
            >
              −
            </button>
            <span class="gusto__cantidad">{{ eleccion.gustos[gusto.id] ?? 0 }}</span>
            <button
              type="button"
              class="gusto__boton"
              :aria-label="`Sumar ${gusto.nombre}`"
              :disabled="elegidasDe(grupo, eleccion) >= grupo.cantidad"
              @click="cambiarGusto(grupo, gusto.id, 1)"
            >
              +
            </button>
          </div>
        </div>
      </fieldset>

      <p v-for="fijo in armada.fijos" :key="fijo.producto.id" class="promo__nota">
        Lleva {{ fijo.cantidad }} {{ fijo.producto.nombre }}.
      </p>

      <p v-if="textoDeLoQueFalta" class="promo__nota">{{ textoDeLoQueFalta }}</p>

      <div class="promo__acciones">
        <BaseBoton variante="secundario" @click="emit('cerrar')">Cancelar</BaseBoton>
        <BaseBoton tipo="submit" :deshabilitado="!completa">Agregar al pedido</BaseBoton>
      </div>
    </form>
  </BaseVentana>
</template>

<style scoped>
.promo {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-4);
}

.promo__precio {
  font-size: var(--tamano-grande);
  font-weight: 600;
  font-variant-numeric: tabular-nums;
}

.promo__nota {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
  font-weight: normal;
}

.grupo {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-2);
  margin: 0;
  padding: 0;
  border: none;
}

.grupo__titulo {
  display: flex;
  gap: var(--espacio-2);
  align-items: baseline;
  padding: 0;
  font-weight: 600;
}

.grupo__atajos {
  display: flex;
  gap: var(--espacio-3);
}

.atajo {
  padding: 0;
  background: none;
  border: none;
  color: var(--rojo-fuerte);
  font-size: var(--tamano-chico);
  text-decoration: underline;
  cursor: pointer;
}

.pizza,
.gusto {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--espacio-3);
}

.formas {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--espacio-2);
  width: 13rem;
}

.formas__opcion {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: var(--espacio-1);
  min-height: 2.5rem;
  border: 2px solid var(--crema-borde);
  border-radius: var(--redondeo);
  font-size: var(--tamano-chico);
  font-weight: 600;
  cursor: pointer;
}

.formas__opcion:has(input:checked) {
  border-color: var(--rojo-fuerte);
  background: var(--rojo-suave);
}

.formas__opcion input {
  margin: 0;
  accent-color: var(--rojo-fuerte);
}

.gusto__contador {
  display: flex;
  align-items: center;
  gap: var(--espacio-2);
}

.gusto__boton {
  width: 2.5rem;
  height: 2.5rem;
  border: 2px solid var(--crema-borde);
  border-radius: var(--redondeo);
  background: var(--crema-claro);
  font-size: var(--tamano-grande);
  cursor: pointer;
}

.gusto__boton:disabled {
  opacity: 0.4;
  cursor: default;
}

.gusto__cantidad {
  min-width: 1.5rem;
  font-variant-numeric: tabular-nums;
  text-align: center;
}

.promo__acciones {
  display: flex;
  justify-content: flex-end;
  gap: var(--espacio-3);
}
</style>
