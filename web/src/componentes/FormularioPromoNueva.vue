<script setup lang="ts">
/**
 * Crear una promo (solo el administrador), en una ventana: su nombre, lo que lleva
 * (con productos de la carta) y sus precios. Muestra cuánto sale suelto, para comparar.
 */
import { computed, reactive, ref, useId } from 'vue'

import BaseAviso from '@/componentes/BaseAviso.vue'
import BaseBoton from '@/componentes/BaseBoton.vue'
import BaseCampo from '@/componentes/BaseCampo.vue'
import BaseVentana from '@/componentes/BaseVentana.vue'
import { ErrorDeApi } from '@/servicios/api'
import { crearPromo, type Producto, type Promo } from '@/servicios/catalogo'
import { formatearPrecio } from '@/utilidades/formato'
import { LARGO_MAXIMO_NOMBRE } from '@/utilidades/productos'
import {
  controlarPromoNueva,
  datosDePromoNueva,
  nuncaConviene,
  opcionesDePromo,
  precioSuelto,
  promoVacia,
  RENGLONES_MAXIMOS,
  type ErroresDePromoNueva,
  type Rango,
} from '@/utilidades/promoNueva'

const props = defineProps<{ productos: Producto[] }>()
const emit = defineEmits<{ guardado: [promo: Promo]; cerrar: [] }>()

const formulario = reactive(promoVacia())
const errores = ref<ErroresDePromoNueva>({})
const errorGeneral = ref('')
const guardando = ref(false)
const idError = useId()

const grupos = computed(() => opcionesDePromo(props.productos))

let ultimoNumero = 1
function agregarRenglon() {
  formulario.renglones.push({ numero: ++ultimoNumero, valor: '', cantidad: '1' })
}
function sacarRenglon(numero: number) {
  formulario.renglones = formulario.renglones.filter((r) => r.numero !== numero)
}

const sueltoEfectivo = computed(() => precioSuelto(formulario.renglones, grupos.value, 'efectivo'))
const sueltoTransferencia = computed(() =>
  precioSuelto(formulario.renglones, grupos.value, 'transferencia'),
)
/** Ej.: "$ 24.000", o "entre $ 24.000 y $ 26.000" si depende de los gustos. */
function textoDe({ minimo, maximo }: Rango): string {
  if (minimo === maximo) return formatearPrecio(minimo)
  return `entre ${formatearPrecio(minimo)} y ${formatearPrecio(maximo)}`
}

/** Los medios en los que la promo sale igual o más cara que comprar todo suelto. */
const noConvieneEn = computed(() => {
  const medios = []
  if (nuncaConviene(formulario.precioEfectivo, sueltoEfectivo.value)) medios.push('en efectivo')
  if (
    formulario.porTransferencia &&
    nuncaConviene(formulario.precioTransferencia, sueltoTransferencia.value)
  )
    medios.push('por transferencia')
  return medios.join(' ni ')
})

async function guardar() {
  errorGeneral.value = ''
  errores.value = controlarPromoNueva(formulario, grupos.value)
  if (Object.keys(errores.value).length) return

  guardando.value = true
  try {
    emit('guardado', await crearPromo(datosDePromoNueva(formulario, grupos.value)))
  } catch (error) {
    if (error instanceof ErrorDeApi && error.codigo === 'promo_repetida')
      errores.value = { nombre: error.message }
    else
      errorGeneral.value =
        error instanceof ErrorDeApi ? error.message : 'Algo salió mal. Probá de nuevo.'
  } finally {
    guardando.value = false
  }
}
</script>

<template>
  <BaseVentana titulo="Nueva promo" @cerrar="emit('cerrar')">
    <form class="formulario" novalidate @submit.prevent="guardar">
      <BaseAviso v-if="errorGeneral" tipo="error">{{ errorGeneral }}</BaseAviso>

      <BaseCampo
        v-model="formulario.nombre"
        etiqueta="Nombre"
        requerido
        :largo-maximo="LARGO_MAXIMO_NOMBRE"
        :error="errores.nombre"
      />

      <fieldset class="lleva" :aria-describedby="errores.lleva ? idError : undefined">
        <legend class="lleva__titulo">Qué lleva</legend>
        <div
          v-for="(renglon, indice) in formulario.renglones"
          :key="renglon.numero"
          class="lleva__renglon"
        >
          <input
            v-model="renglon.cantidad"
            class="lleva__entrada lleva__cantidad"
            inputmode="numeric"
            autocomplete="off"
            :aria-label="`Cantidad del renglón ${indice + 1}`"
          />
          <select
            v-model="renglon.valor"
            class="lleva__entrada lleva__selector"
            :aria-label="`Qué lleva el renglón ${indice + 1}`"
          >
            <option value="" disabled>Elegí qué lleva</option>
            <optgroup v-for="grupo in grupos" :key="grupo.nombre" :label="grupo.nombre">
              <option v-for="opcion in grupo.opciones" :key="opcion.valor" :value="opcion.valor">
                {{ opcion.nombre }}
              </option>
            </optgroup>
          </select>
          <button
            v-if="formulario.renglones.length > 1"
            type="button"
            class="lleva__sacar"
            :aria-label="`Sacar el renglón ${indice + 1}`"
            @click="sacarRenglon(renglon.numero)"
          >
            ✕
          </button>
        </div>
        <p v-if="errores.lleva" :id="idError" class="lleva__error">{{ errores.lleva }}</p>
        <BaseBoton
          v-if="formulario.renglones.length < RENGLONES_MAXIMOS"
          variante="secundario"
          @click="agregarRenglon"
        >
          Agregar otro
        </BaseBoton>
      </fieldset>

      <p v-if="sueltoEfectivo && sueltoTransferencia" class="formulario__nota" role="status">
        Suelto sale {{ textoDe(sueltoEfectivo) }} en efectivo y
        {{ textoDe(sueltoTransferencia) }} por transferencia.
      </p>

      <BaseCampo
        v-model="formulario.precioEfectivo"
        etiqueta="Precio en efectivo"
        teclado="numeric"
        requerido
        :error="errores.precioEfectivo"
      />

      <label class="formulario__interruptor">
        <input v-model="formulario.porTransferencia" type="checkbox" />
        <span>
          <strong>También por transferencia</strong>
          <span class="formulario__nota">Sin marcar, la promo vale solo en efectivo.</span>
        </span>
      </label>

      <BaseCampo
        v-if="formulario.porTransferencia"
        v-model="formulario.precioTransferencia"
        etiqueta="Precio por transferencia"
        teclado="numeric"
        requerido
        :error="errores.precioTransferencia"
      />

      <BaseAviso v-if="noConvieneEn">
        Con ese precio la promo no se va a aplicar {{ noConvieneEn }}: suelto sale igual o menos.
      </BaseAviso>

      <p class="formulario__nota">
        Lo que lleva no se puede cambiar después: habría que desactivarla y crear otra.
      </p>

      <div class="formulario__acciones">
        <BaseBoton variante="secundario" @click="emit('cerrar')">Cancelar</BaseBoton>
        <BaseBoton tipo="submit" :cargando="guardando">Crear</BaseBoton>
      </div>
    </form>
  </BaseVentana>
</template>

<style scoped>
.formulario {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-4);
}

.formulario__nota {
  display: block;
  color: var(--texto-suave);
  font-size: var(--tamano-chico);
}

.formulario__interruptor {
  display: flex;
  align-items: flex-start;
  gap: var(--espacio-3);
  cursor: pointer;
}

.formulario__interruptor input {
  width: 1.5rem;
  height: 1.5rem;
  margin: 0;
  accent-color: var(--rojo-fuerte);
}

.formulario__acciones {
  display: flex;
  justify-content: flex-end;
  gap: var(--espacio-3);
  margin-top: var(--espacio-2);
}

.lleva {
  display: flex;
  flex-direction: column;
  gap: var(--espacio-2);
  min-width: 0;
  margin: 0;
  padding: 0;
  border: 0;
}

.lleva__titulo {
  margin-bottom: var(--espacio-1);
  padding: 0;
  font-size: var(--tamano-chico);
  font-weight: 600;
}

.lleva__renglon {
  display: flex;
  gap: var(--espacio-2);
}

.lleva__entrada {
  min-height: var(--alto-tocable);
  padding: 0 var(--espacio-3);
  background: var(--crema-claro);
  border: 2px solid var(--crema-borde);
  border-radius: var(--redondeo);
}

.lleva__cantidad {
  width: 4rem;
  text-align: center;
}

.lleva__selector {
  flex: 1;
  min-width: 0;
}

.lleva__sacar {
  min-width: var(--alto-tocable);
  min-height: var(--alto-tocable);
  background: none;
  border: 2px solid var(--crema-borde);
  border-radius: var(--redondeo);
  cursor: pointer;
}

.lleva__error {
  color: var(--rojo-oscuro);
  font-size: var(--tamano-chico);
}
</style>
