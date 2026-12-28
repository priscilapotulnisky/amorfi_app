/*
  Store de impresión (Pinia): la comanda que se va a imprimir. La plantilla de la app la
  dibuja en una zona que solo se ve al imprimir (ver ComandaImpresa y base.css).
*/
import { nextTick, ref } from 'vue'
import { defineStore } from 'pinia'

import type { Comanda } from '@/utilidades/comanda'

export const useImpresion = defineStore('impresion', () => {
  const comanda = ref<Comanda | null>(null)

  /** Pone la comanda en la zona de impresión y abre la ventana de imprimir del navegador. */
  async function imprimirComanda(nueva: Comanda) {
    comanda.value = nueva
    await nextTick() // que la comanda ya esté dibujada antes de imprimir
    window.print()
  }

  return { comanda, imprimirComanda }
})
