<script setup lang="ts">
/**
 * Los pedidos guardados sin cobrar, del más viejo al más nuevo. "Abrir" lo pone en el
 * pedido de la pantalla (para agregar cosas o cobrarlo); "Cancelar" pide confirmación y
 * devuelve su stock. El que está abierto en pantalla se marca. Para no perder lo que se
 * está armando, solo se abre uno cuando el pedido de la pantalla está vacío.
 */
import { ref } from 'vue'

import BaseBoton from '@/componentes/BaseBoton.vue'
import VentanaDeConfirmacion from '@/componentes/VentanaDeConfirmacion.vue'
import { useImpresion } from '@/almacenes/impresion'
import { usePedido } from '@/almacenes/pedido'
import type { Producto } from '@/servicios/catalogo'
import { cancelarPedido, type Pedido } from '@/servicios/pedidos'
import { formatearHora } from '@/utilidades/formato'
import { comandaDePedido } from '@/utilidades/comanda'
import { resumirPedido } from '@/utilidades/pedidos'

const props = defineProps<{
  pedidos: Pedido[]
  carta: Producto[] // todos los productos (también los desactivados), para los nombres
}>()
const emit = defineEmits<{ abrir: [pedido: Pedido]; cancelado: [pedido: Pedido] }>()

const pedido = usePedido()
const impresion = useImpresion()
// El pedido que se está por cancelar (con la ventana de confirmación abierta).
const porCancelar = ref<Pedido | null>(null)

async function cancelar() {
  if (porCancelar.value) await cancelarPedido(porCancelar.value.id)
}

function alCancelar() {
  const cancelado = porCancelar.value
  porCancelar.value = null
  if (cancelado) emit('cancelado', cancelado)
}

function titulo(p: Pedido): string {
  return `#${p.id}${p.cliente ? ` · ${p.cliente}` : ''}`
}
</script>

<template>
  <section v-if="props.pedidos.length" class="por-cobrar" aria-labelledby="titulo-por-cobrar">
    <h2 id="titulo-por-cobrar" class="por-cobrar__titulo">
      Por cobrar <span class="por-cobrar__cuenta">{{ props.pedidos.length }}</span>
    </h2>
    <ul class="por-cobrar__lista">
      <li
        v-for="p in props.pedidos"
        :key="p.id"
        class="por-cobrar__pedido"
        :class="{ 'por-cobrar__pedido--abierto': pedido.pedidoGuardado === p.id }"
      >
        <div class="por-cobrar__datos">
          <p class="por-cobrar__nombre">
            {{ titulo(p) }} <span class="por-cobrar__hora">{{ formatearHora(p.creado_en) }}</span>
          </p>
          <p class="por-cobrar__items">{{ resumirPedido(p, props.carta) }}</p>
          <p v-if="p.nota" class="por-cobrar__nota">{{ p.nota }}</p>
        </div>
        <div class="por-cobrar__acciones">
          <BaseBoton variante="secundario" :deshabilitado="!pedido.vacio" @click="emit('abrir', p)">
            {{ pedido.pedidoGuardado === p.id ? 'Abierto' : 'Abrir' }}
          </BaseBoton>
          <button
            type="button"
            class="por-cobrar__enlace"
            :aria-label="`Imprimir la comanda del pedido ${titulo(p)}`"
            @click="impresion.imprimirComanda(comandaDePedido(p, props.carta))"
          >
            Imprimir
          </button>
          <button type="button" class="por-cobrar__enlace" @click="porCancelar = p">
            Cancelar
          </button>
        </div>
      </li>
    </ul>
    <p v-if="!pedido.vacio" class="por-cobrar__ayuda">
      Para abrir otro, primero guardá, cobrá o vaciá el pedido que está en pantalla.
    </p>

    <VentanaDeConfirmacion
      v-if="porCancelar"
      titulo="Cancelar el pedido"
      texto-del-boton="Cancelar el pedido"
      :accion="cancelar"
      @hecho="alCancelar"
      @cerrar="porCancelar = null"
    >
      <p>
        ¿Cancelar el pedido {{ titulo(porCancelar) }}? Lo que llevaba vuelve al stock y ya no se
        puede cobrar.
      </p>
    </VentanaDeConfirmacion>
  </section>
</template>

<style scoped>
.por-cobrar {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-3);
}

.por-cobrar__titulo {
  display: flex;
  align-items: center;
  gap: var(--espacio-2);
  font-size: var(--tamano-grande);
}

.por-cobrar__cuenta {
  min-width: 1.75rem;
  padding: 0 var(--espacio-2);
  border-radius: 999px;
  background: var(--rojo-fuerte);
  color: white;
  font-size: var(--tamano-chico);
  text-align: center;
}

.por-cobrar__lista {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(16rem, 1fr));
  gap: var(--espacio-3);
  margin: 0;
  padding: 0;
  list-style: none;
}

.por-cobrar__pedido {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: var(--espacio-3);
  padding: var(--espacio-3);
  background: var(--crema-claro);
  border: 2px solid transparent;
  border-radius: var(--redondeo);
  box-shadow: var(--sombra);
}

.por-cobrar__pedido--abierto {
  border-color: var(--rojo-fuerte);
}

.por-cobrar__nombre {
  font-weight: 600;
}

.por-cobrar__hora,
.por-cobrar__nota {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
  font-weight: normal;
}

.por-cobrar__ayuda {
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
}

.por-cobrar__items {
  font-size: var(--tamano-chico);
}

.por-cobrar__acciones {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--espacio-2);
}

.por-cobrar__enlace {
  padding: var(--espacio-1) var(--espacio-2);
  background: none;
  border: none;
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
  text-decoration: underline;
  cursor: pointer;
}
</style>
