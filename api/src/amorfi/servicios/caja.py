"""Casos de uso de la caja: abrirla, cargar y anular gastos e ingresos, ver cuánto
debería haber y cerrarla.

En cada medio debería haber: inicial + lo cobrado en las ventas vigentes + los ingresos
vigentes - los gastos vigentes. Lo cobrado con crédito entra a Mercado Pago (suma a
transferencia). Los ingresos (ej.: alguien trae cambio) no son ventas: no suman a lo vendido.
Al cerrar se guarda una foto de esos números, y la caja ya no cambia.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.exc import IntegrityError

from amorfi.modelos import Caja, Gasto, Ingreso, MedioDePago
from amorfi.repositorios import cajas, gastos, ingresos, transaccion, ventas
from amorfi.repositorios.ventas import TotalesDeVentas

# --- Errores ---


class CajaYaAbierta(Exception):
    def __init__(self) -> None:
        super().__init__("Ya hay una caja abierta: hay que cerrarla antes de abrir otra.")


class NoHayCajaAbierta(Exception):
    def __init__(self) -> None:
        super().__init__("No hay ninguna caja abierta.")


class CajaNoEncontrada(Exception):
    def __init__(self) -> None:
        super().__init__("No existe esa caja.")


class CajaCerrada(Exception):
    def __init__(self) -> None:
        super().__init__("Esa caja ya está cerrada: no se puede cambiar.")


class MontoInvalido(Exception):
    def __init__(self, mensaje: str) -> None:
        super().__init__(mensaje)


class DescripcionVacia(Exception):
    def __init__(self, que: str = "gasto") -> None:
        super().__init__(f"El {que} tiene que tener una descripción.")


class GastoNoEncontrado(Exception):
    def __init__(self) -> None:
        super().__init__("No existe ese gasto.")


class GastoYaAnulado(Exception):
    def __init__(self) -> None:
        super().__init__("Ese gasto ya estaba anulado.")


class IngresoNoEncontrado(Exception):
    def __init__(self) -> None:
        super().__init__("No existe ese ingreso.")


class IngresoYaAnulado(Exception):
    def __init__(self) -> None:
        super().__init__("Ese ingreso ya estaba anulado.")


# --- Cuánto debería haber ---


@dataclass(frozen=True)
class ResumenDeCaja:
    """La caja con sus números: lo inicial, lo cobrado, lo que entró y salió, y lo que
    debería haber."""

    caja: Caja
    cantidad_de_ventas: int
    ventas_efectivo: int
    ventas_transferencia: int
    gastos_efectivo: int
    gastos_transferencia: int
    ventas_credito: int = 0  # lo cobrado con crédito: entra a Mercado Pago
    ingresos_efectivo: int = 0
    ingresos_transferencia: int = 0

    @property
    def total_vendido(self) -> int:
        """Solo las ventas: los ingresos no son ventas."""
        return self.ventas_efectivo + self.ventas_transferencia + self.ventas_credito

    @property
    def efectivo_esperado(self) -> int:
        return (
            self.caja.efectivo_inicial
            + self.ventas_efectivo
            + self.ingresos_efectivo
            - self.gastos_efectivo
        )

    @property
    def transferencia_esperada(self) -> int:
        return (
            self.caja.transferencia_inicial
            + self.ventas_transferencia
            + self.ventas_credito
            + self.ingresos_transferencia
            - self.gastos_transferencia
        )


def resumir_varias(lista: Sequence[Caja]) -> list[ResumenDeCaja]:
    """Los números de varias cajas, calculados en la base: tres consultas para todas
    (no tres por caja), sin traer las ventas."""
    ids = {caja.id for caja in lista}
    vendido = ventas.totales_por_caja(ids)
    gastado = gastos.totales_por_caja(ids)
    entrado = ingresos.totales_por_caja(ids)
    sin_ventas = TotalesDeVentas(0, 0, 0)

    resumenes = []
    for caja in lista:
        vendido_en_la_caja = vendido.get(caja.id, sin_ventas)
        gastado_en_la_caja = gastado.get(caja.id, {})
        entrado_en_la_caja = entrado.get(caja.id, {})
        resumenes.append(
            ResumenDeCaja(
                caja=caja,
                cantidad_de_ventas=vendido_en_la_caja.cantidad,
                ventas_efectivo=vendido_en_la_caja.efectivo,
                ventas_transferencia=vendido_en_la_caja.transferencia,
                ventas_credito=vendido_en_la_caja.credito,
                gastos_efectivo=gastado_en_la_caja.get(MedioDePago.EFECTIVO, 0),
                gastos_transferencia=gastado_en_la_caja.get(MedioDePago.TRANSFERENCIA, 0),
                ingresos_efectivo=entrado_en_la_caja.get(MedioDePago.EFECTIVO, 0),
                ingresos_transferencia=entrado_en_la_caja.get(MedioDePago.TRANSFERENCIA, 0),
            )
        )
    return resumenes


def resumir(caja: Caja) -> ResumenDeCaja:
    """Los números de una caja."""
    return resumir_varias([caja])[0]


# --- Abrir, consultar y cerrar ---


def abrir_caja(efectivo_inicial: int, transferencia_inicial: int, usuario_id: int) -> Caja:
    """Abre la caja de la jornada. Lanza CajaYaAbierta si ya hay una."""
    if efectivo_inicial < 0 or transferencia_inicial < 0:
        raise MontoInvalido("Los montos iniciales no pueden ser negativos.")
    if cajas.buscar_abierta() is not None:
        raise CajaYaAbierta()

    caja = Caja(
        abierta_por_id=usuario_id,
        efectivo_inicial=efectivo_inicial,
        transferencia_inicial=transferencia_inicial,
    )
    try:
        cajas.agregar(caja)
    except IntegrityError:
        # Dos aperturas al mismo tiempo: la base deja pasar solo una (índice único).
        transaccion.deshacer()
        raise CajaYaAbierta() from None
    transaccion.confirmar()
    return caja


def caja_abierta(bloquear: bool = False) -> Caja:
    """La caja abierta. Lanza NoHayCajaAbierta si no hay ninguna."""
    caja = cajas.buscar_abierta(bloquear)
    if caja is None:
        raise NoHayCajaAbierta()
    return caja


def consultar_caja(id_caja: int) -> ResumenDeCaja:
    """Una caja (abierta o cerrada) con sus números. Lanza CajaNoEncontrada."""
    caja = cajas.buscar_por_id(id_caja)
    if caja is None:
        raise CajaNoEncontrada()
    return resumir(caja)


def cerrar_caja(usuario_id: int) -> ResumenDeCaja:
    """Cierra la caja abierta y guarda la foto de lo que debería haber en cada medio."""
    caja = caja_abierta(bloquear=True)
    resumen = resumir(caja)

    caja.cerrada_en = datetime.now(UTC)
    caja.cerrada_por_id = usuario_id
    caja.efectivo_esperado = resumen.efectivo_esperado
    caja.transferencia_esperada = resumen.transferencia_esperada
    transaccion.confirmar()
    return resumen


# --- Gastos ---


def cargar_gasto(descripcion: str, monto: int, medio: MedioDePago, usuario_id: int) -> Gasto:
    """Anota un gasto en la caja abierta. Lanza NoHayCajaAbierta si no hay ninguna."""
    descripcion = descripcion.strip()
    if not descripcion:
        raise DescripcionVacia()
    if monto <= 0:
        raise MontoInvalido("El monto del gasto tiene que ser mayor que cero.")

    caja = caja_abierta(bloquear=True)
    gasto = Gasto(
        caja_id=caja.id, usuario_id=usuario_id, descripcion=descripcion, monto=monto, medio=medio
    )
    gastos.agregar(gasto)
    transaccion.confirmar()
    return gasto


def anular_gasto(id_gasto: int, usuario_id: int) -> Gasto:
    """Anula un gasto (no se borra). Solo si su caja sigue abierta."""
    gasto = gastos.buscar_por_id(id_gasto)
    if gasto is None:
        raise GastoNoEncontrado()
    if gasto.anulado:
        raise GastoYaAnulado()
    abierta = cajas.buscar_abierta(bloquear=True)
    if abierta is None or abierta.id != gasto.caja_id:
        raise CajaCerrada()

    gasto.anulado_en = datetime.now(UTC)
    gasto.anulado_por_id = usuario_id
    transaccion.confirmar()
    return gasto


# --- Ingresos ---


def cargar_ingreso(descripcion: str, monto: int, medio: MedioDePago, usuario_id: int) -> Ingreso:
    """Anota plata que entra a la caja abierta sin ser una venta (ej.: alguien trae cambio).

    Lanza NoHayCajaAbierta si no hay ninguna.
    """
    descripcion = descripcion.strip()
    if not descripcion:
        raise DescripcionVacia("ingreso")
    if monto <= 0:
        raise MontoInvalido("El monto del ingreso tiene que ser mayor que cero.")

    caja = caja_abierta(bloquear=True)
    ingreso = Ingreso(
        caja_id=caja.id, usuario_id=usuario_id, descripcion=descripcion, monto=monto, medio=medio
    )
    ingresos.agregar(ingreso)
    transaccion.confirmar()
    return ingreso


def anular_ingreso(id_ingreso: int, usuario_id: int) -> Ingreso:
    """Anula un ingreso (no se borra). Solo si su caja sigue abierta."""
    ingreso = ingresos.buscar_por_id(id_ingreso)
    if ingreso is None:
        raise IngresoNoEncontrado()
    if ingreso.anulado:
        raise IngresoYaAnulado()
    abierta = cajas.buscar_abierta(bloquear=True)
    if abierta is None or abierta.id != ingreso.caja_id:
        raise CajaCerrada()

    ingreso.anulado_en = datetime.now(UTC)
    ingreso.anulado_por_id = usuario_id
    transaccion.confirmar()
    return ingreso
