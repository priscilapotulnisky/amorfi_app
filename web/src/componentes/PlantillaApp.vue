<script setup lang="ts">
/*
  El armazón de las pantallas con sesión: encabezado arriba y menú.
  En el celular el menú va abajo (a mano del pulgar); en la compu, al costado.
  También tiene la zona de impresión: el ticket que se manda a imprimir, una comanda o el
  resumen de una caja (solo se ve al imprimir; va directo en <body> para poder ocultar
  todo lo demás).
*/
import { computed, ref } from 'vue'
import { RouterLink, RouterView, useRouter } from 'vue-router'

import BaseIcono from '@/componentes/BaseIcono.vue'
import ComandaImpresa from '@/componentes/ComandaImpresa.vue'
import TicketDeCaja from '@/componentes/TicketDeCaja.vue'
import LogoAmorfi from '@/componentes/LogoAmorfi.vue'
import { opcionesPara } from '@/componentes/menu'
import { useImpresion } from '@/almacenes/impresion'
import { useSesion } from '@/almacenes/sesion'

const sesion = useSesion()
const impresion = useImpresion()
const router = useRouter()
const saliendo = ref(false)

const opciones = computed(() => opcionesPara(sesion.esAdministrador))

async function salir() {
  saliendo.value = true
  try {
    await sesion.salir()
  } catch {
    // Aunque la API no responda, la sesión se olvida acá y se vuelve al login.
  } finally {
    saliendo.value = false
    await router.push({ name: 'login' })
  }
}
</script>

<template>
  <Teleport to="body">
    <div class="zona-de-impresion">
      <ComandaImpresa v-if="impresion.comanda" :comanda="impresion.comanda" />
      <TicketDeCaja v-else-if="impresion.ticket?.tipo === 'caja'" :caja="impresion.ticket.caja" />
    </div>
  </Teleport>
  <div class="plantilla">
    <header class="encabezado">
      <RouterLink :to="{ name: 'inicio' }" class="encabezado__logo" aria-label="Ir al inicio">
        <LogoAmorfi />
      </RouterLink>
      <div class="encabezado__usuario">
        <span class="encabezado__nombre">{{ sesion.usuario?.nombre }}</span>
        <button
          type="button"
          class="encabezado__salir"
          :disabled="saliendo"
          :aria-busy="saliendo"
          @click="salir"
        >
          <BaseIcono nombre="salir" />
          <span>Salir</span>
        </button>
      </div>
    </header>

    <nav class="menu" aria-label="Menú principal">
      <RouterLink
        v-for="opcion in opciones"
        :key="opcion.nombre"
        :to="{ name: opcion.nombre }"
        class="menu__opcion"
        exact-active-class="menu__opcion--activa"
      >
        <BaseIcono :nombre="opcion.icono" />
        <span>{{ opcion.texto }}</span>
      </RouterLink>
    </nav>

    <main class="contenido">
      <RouterView />
    </main>
  </div>
</template>

<style scoped>
/* --- Celular (lo primero): encabezado arriba, contenido, menú fijo abajo --- */

.plantilla {
  --alto-del-menu: 4rem;

  min-height: 100dvh;
}

.encabezado {
  position: sticky;
  top: 0;
  z-index: 10;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: var(--espacio-4);
  padding: var(--espacio-2) var(--espacio-4);
  background: var(--crema);
  border-bottom: 1px solid var(--crema-borde);
}

.encabezado__logo {
  width: 7rem;
}

.encabezado__usuario {
  display: flex;
  align-items: center;
  gap: var(--espacio-2);
  min-width: 0;
}

.encabezado__nombre {
  overflow: hidden;
  font-weight: 600;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.encabezado__salir {
  display: inline-flex;
  align-items: center;
  gap: var(--espacio-1);
  min-height: 2.75rem;
  padding: 0 var(--espacio-3);
  background: none;
  border: none;
  border-radius: var(--redondeo);
  color: var(--texto-suave);
  cursor: pointer;
}

.encabezado__salir:hover:not(:disabled) {
  background: var(--crema-borde);
  color: var(--texto);
}

.menu {
  position: fixed;
  inset: auto 0 0;
  z-index: 10;
  display: flex;
  justify-content: space-around;
  /* El espacio de abajo del iPhone (la rayita) no tapa los botones. */
  padding-bottom: env(safe-area-inset-bottom);
  background: var(--crema-claro);
  box-shadow: 0 -2px 12px rgb(42 31 26 / 8%);
}

.menu__opcion {
  display: flex;
  flex: 1;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 2px;
  min-height: var(--alto-del-menu);
  color: var(--texto-suave);
  font-size: 0.75rem;
  font-weight: 600;
  text-decoration: none;
}

.menu__opcion--activa {
  color: var(--rojo-fuerte);
}

.contenido {
  padding: var(--espacio-5) var(--espacio-4);
  /* Que el menú de abajo no tape lo último de la pantalla. */
  padding-bottom: calc(var(--alto-del-menu) + env(safe-area-inset-bottom) + var(--espacio-5));
}

/* --- Compu y tablet en horizontal: menú al costado --- */

@media (width >= 48rem) {
  .plantilla {
    display: grid;
    grid-template-areas:
      'encabezado encabezado'
      'menu contenido';
    grid-template-columns: 14rem 1fr;
    grid-template-rows: auto 1fr;
  }

  .encabezado {
    grid-area: encabezado;
    padding: var(--espacio-3) var(--espacio-5);
  }

  .encabezado__logo {
    width: 9rem;
  }

  .menu {
    position: sticky;
    top: 4.5rem;
    grid-area: menu;
    flex-direction: column;
    justify-content: flex-start;
    gap: var(--espacio-1);
    align-self: start;
    padding: var(--espacio-4) var(--espacio-3);
    background: none;
    box-shadow: none;
  }

  .menu__opcion {
    flex: none;
    flex-direction: row;
    justify-content: flex-start;
    gap: var(--espacio-3);
    min-height: var(--alto-tocable);
    padding: 0 var(--espacio-4);
    border-radius: var(--redondeo);
    font-size: var(--tamano-normal);
  }

  .menu__opcion:hover {
    background: var(--crema-borde);
    color: var(--texto);
  }

  .menu__opcion--activa,
  .menu__opcion--activa:hover {
    background: var(--rojo-fuerte);
    color: var(--texto-sobre-rojo);
  }

  .contenido {
    grid-area: contenido;
    width: 100%;
    max-width: 72rem;
    padding: var(--espacio-5) var(--espacio-6);
  }
}
</style>
