<script setup lang="ts">
/**
 * Los productos para sumar al pedido: un buscador y un botón por producto, por categoría.
 * Los que llevan stock muestran cuántos quedan (descontando lo que ya está en el pedido).
 * Si no queda, se puede vender igual (se arma en el momento): solo se avisa.
 * Las pizzas tienen dos botones, Piedra y Molde: un clic la suma con esa forma.
 * Arriba, los botones para sumar un miti miti o un ítem libre.
 */
import { computed, ref } from 'vue'

import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseCampo from '@/componentes/BaseCampo.vue'
import VentanaItemLibre from '@/componentes/VentanaItemLibre.vue'
import VentanaMitiMiti from '@/componentes/VentanaMitiMiti.vue'
import { precioSegunMedio, usePedido } from '@/almacenes/pedido'
import type { Producto } from '@/servicios/catalogo'
import { agruparProductos, FORMAS } from '@/utilidades/carta'
import { formatearPrecio } from '@/utilidades/formato'

const props = defineProps<{
  productos: Producto[]
  stock: Map<number, number> // solo los productos que llevan stock
}>()

const pedido = usePedido()
const busqueda = ref('')
// La ventana abierta (o null si no hay ninguna).
const ventana = ref<'miti_miti' | 'libre' | null>(null)

const pizzas = computed(() => props.productos.filter((p) => p.categoria === 'pizza'))

const grupos = computed(() => agruparProductos(props.productos, busqueda.value))

/** Cuántos quedan para vender, o null si el producto no lleva stock. */
function quedan(producto: Producto): number | null {
  const enStock = props.stock.get(producto.id)
  return enStock === undefined ? null : enStock - pedido.unidadesDe(producto.id)
}
</script>

<template>
  <div class="elegir">
    <div class="elegir__especiales">
      <BaseBoton
        variante="secundario"
        :deshabilitado="!pizzas.length"
        @click="ventana = 'miti_miti'"
      >
        Miti miti
      </BaseBoton>
      <BaseBoton variante="secundario" @click="ventana = 'libre'">Ítem libre</BaseBoton>
    </div>

    <BaseCampo v-model="busqueda" etiqueta="Buscar producto" tipo="search" />

    <p v-if="!grupos.length" class="elegir__vacio">
      No hay nada que coincida con “{{ busqueda }}”.
    </p>

    <section v-for="grupo in grupos" :key="grupo.categoria" class="elegir__grupo">
      <h2 class="elegir__subtitulo">{{ grupo.nombre }}</h2>
      <div class="elegir__botones">
        <template v-for="producto in grupo.productos" :key="producto.id">
          <div v-if="producto.categoria === 'pizza'" class="producto producto--pizza">
            <span class="producto__nombre">{{ producto.nombre }}</span>
            <span class="producto__datos">
              {{ formatearPrecio(precioSegunMedio(producto, pedido.medio)) }}
            </span>
            <div class="producto__formas">
              <button
                v-for="{ forma, texto } in FORMAS"
                :key="forma"
                type="button"
                class="producto__forma"
                :aria-label="`Sumar ${producto.nombre} ${forma === 'piedra' ? 'a la piedra' : 'al molde'}`"
                @click="pedido.sumar(producto, forma)"
              >
                {{ texto }}
                <span v-if="pedido.unidadesDe(producto.id, forma)" class="producto__en-pedido">
                  {{ pedido.unidadesDe(producto.id, forma) }}
                </span>
              </button>
            </div>
          </div>
          <button v-else type="button" class="producto" @click="pedido.sumar(producto)">
            <span class="producto__nombre">{{ producto.nombre }}</span>
            <span class="producto__datos">
              <span>{{ formatearPrecio(precioSegunMedio(producto, pedido.medio)) }}</span>
              <span
                v-if="quedan(producto) !== null"
                class="producto__stock"
                :class="{
                  'producto__stock--poco': quedan(producto)! > 0 && quedan(producto)! <= 3,
                  'producto__stock--sin': quedan(producto)! <= 0,
                }"
              >
                {{ quedan(producto)! > 0 ? `Quedan ${quedan(producto)}` : 'Sin stock' }}
              </span>
            </span>
          </button>
        </template>
      </div>
    </section>

    <VentanaMitiMiti v-if="ventana === 'miti_miti'" :pizzas="pizzas" @cerrar="ventana = null" />
    <VentanaItemLibre v-if="ventana === 'libre'" @cerrar="ventana = null" />
  </div>
</template>

<style scoped>
.elegir {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-4);
}

.elegir__especiales {
  display: flex;
  flex-wrap: wrap;
  gap: var(--espacio-2);
}

.elegir__vacio {
  color: var(--texto-suave);
}

.elegir__grupo {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-2);
}

.elegir__subtitulo {
  color: var(--rojo-fuerte);
  font-size: var(--tamano-normal);
}

.elegir__botones {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(9.5rem, 1fr));
  gap: var(--espacio-2);
}

.producto {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: var(--espacio-1);
  min-height: 4.25rem;
  padding: var(--espacio-2) var(--espacio-3);
  background: var(--crema-claro);
  border: 2px solid var(--crema-borde);
  border-radius: var(--redondeo);
  color: var(--texto);
  text-align: left;
  cursor: pointer;
  transition: border-color 0.15s;
}

.producto:hover {
  border-color: var(--rojo-amorfi);
}

.producto:active {
  background: var(--rojo-suave);
}

/* La pizza no es un botón: adentro tiene los dos (Piedra y Molde). */
.producto--pizza {
  cursor: default;
}

.producto--pizza:hover {
  border-color: var(--crema-borde);
}

.producto--pizza:active {
  background: var(--crema-claro);
}

.producto__formas {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: var(--espacio-1);
}

.producto__forma {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: var(--espacio-1);
  min-height: 2.25rem;
  padding: 0 var(--espacio-2);
  background: white;
  border: 2px solid var(--crema-borde);
  border-radius: var(--redondeo);
  color: var(--texto);
  font-size: var(--tamano-chico);
  font-weight: 600;
  cursor: pointer;
  transition: border-color 0.15s;
}

.producto__forma:hover {
  border-color: var(--rojo-amorfi);
}

.producto__forma:active {
  background: var(--rojo-suave);
}

/* Cuántas de esa forma ya hay en el pedido. */
.producto__en-pedido {
  min-width: 1.25rem;
  padding: 0 var(--espacio-1);
  background: var(--rojo-amorfi);
  border-radius: 999px;
  color: white;
  font-size: 0.75rem;
  font-variant-numeric: tabular-nums;
}

.producto__nombre {
  font-weight: 600;
  line-height: 1.2;
}

.producto__datos {
  display: flex;
  justify-content: space-between;
  gap: var(--espacio-2);
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
  font-variant-numeric: tabular-nums;
}

.producto__stock--poco {
  color: var(--rojo-oscuro);
  font-weight: 600;
}

/* Sin stock: es un aviso (se arma en el momento), no un bloqueo. */
.producto__stock--sin {
  padding: 0 var(--espacio-1);
  background: var(--ambar-suave);
  border-radius: 999px;
  color: var(--ambar);
  font-weight: 600;
}
</style>
