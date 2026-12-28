/*
  Store de impresión (Pinia): el ticket que se va a imprimir en la impresora de tickets.
  Puede ser una comanda para la cocina o el resumen de una caja. La plantilla de la app
  lo dibuja en una zona que solo se ve al imprimir (ver PlantillaApp y base.css).
*/
import { computed, nextTick, ref } from 'vue'
import { defineStore } from 'pinia'

import type { Caja } from '@/servicios/caja'
import type { Comanda } from '@/utilidades/comanda'

export type Ticket = { tipo: 'comanda'; comanda: Comanda } | { tipo: 'caja'; caja: Caja }

export const useImpresion = defineStore('impresion', () => {
  const ticket = ref<Ticket | null>(null)

  /** La comanda que hay para imprimir (o null si el ticket es de otra cosa). */
  const comanda = computed(() => (ticket.value?.tipo === 'comanda' ? ticket.value.comanda : null))

  /** Pone el ticket en la zona de impresión y abre la ventana de imprimir del navegador. */
  async function imprimir(nuevo: Ticket) {
    ticket.value = nuevo
    await nextTick() // que el ticket ya esté dibujado antes de imprimir
    window.print()
  }

  function imprimirComanda(nueva: Comanda) {
    return imprimir({ tipo: 'comanda', comanda: nueva })
  }

  /** El resumen de una caja: el cierre (si está cerrada) o cómo viene (si está abierta). */
  function imprimirCaja(caja: Caja) {
    return imprimir({ tipo: 'caja', caja })
  }

  return { ticket, comanda, imprimir, imprimirComanda, imprimirCaja }
})
