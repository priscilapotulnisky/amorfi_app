"""Casos de uso del historial: las ventas y las cajas de días anteriores."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone

from amorfi.modelos import Categoria, FormaDePizza, TipoDeItem, Venta
from amorfi.repositorios import cajas, productos, ventas
from amorfi.repositorios.ventas import ItemsVendidos
from amorfi.servicios.caja import ResumenDeCaja, resumir_varias

# La hora de Argentina: UTC-3 todo el año (no hay horario de verano desde 2009).
# Fijo, en vez de la base de zonas horarias: así no hace falta otra dependencia.
HORA_ARGENTINA = timezone(timedelta(hours=-3), "ART")


@dataclass(frozen=True)
class Pagina[Elemento]:
    """Una página de resultados, y cuántos hay en total (para armar el paginado)."""

    elementos: Sequence[Elemento]
    total: int
    pagina: int
    por_pagina: int


@dataclass(frozen=True)
class FiltrosDeVentas:
    desde: date | None = None  # incluido
    hasta: date | None = None  # incluido
    caja_id: int | None = None
    incluir_anuladas: bool = True
    pagina: int = 1
    por_pagina: int = 50


def comienzo_del_dia(dia: date) -> datetime:
    """Las 00:00 de ese día, en hora de Argentina."""
    return datetime.combine(dia, time.min, tzinfo=HORA_ARGENTINA)


def limites(desde: date | None, hasta: date | None) -> tuple[datetime | None, datetime | None]:
    """Los días (de Argentina, los dos incluidos) como momentos: desde incluido, hasta
    excluido (las 00:00 del día siguiente)."""
    return (
        comienzo_del_dia(desde) if desde else None,
        comienzo_del_dia(hasta + timedelta(days=1)) if hasta else None,
    )


def listar_ventas(filtros: FiltrosDeVentas) -> Pagina[Venta]:
    """Las ventas que cumplen los filtros, en orden de llegada (la más vieja primero), de a
    páginas.

    Las fechas son días de Argentina: "hasta" incluye todo ese día.
    """
    desde, hasta = limites(filtros.desde, filtros.hasta)
    encontradas, total = ventas.listar(
        desde,
        hasta,
        filtros.caja_id,
        filtros.incluir_anuladas,
        salteo=(filtros.pagina - 1) * filtros.por_pagina,
        limite=filtros.por_pagina,
    )
    return Pagina(encontradas, total, filtros.pagina, filtros.por_pagina)


def listar_cajas(pagina: int = 1, por_pagina: int = 50) -> Pagina[ResumenDeCaja]:
    """Las cajas con sus números, de la más nueva a la más vieja, de a páginas."""
    encontradas, total = cajas.listar(salteo=(pagina - 1) * por_pagina, limite=por_pagina)
    return Pagina(resumir_varias(encontradas), total, pagina, por_pagina)


# --- Resumen por producto (solo el administrador) ---


@dataclass(frozen=True)
class LineaDeResumen:
    """Cuánto se vendió de un producto (o de un ítem libre) en el período."""

    producto_id: int | None  # vacío en los ítems libres
    nombre: str
    categoria: Categoria | None  # vacía en los ítems libres
    mitades: int  # en mitades, por el miti miti: 2 = una unidad
    importe: int  # a precio de lista: antes de promos y descuentos
    forma: FormaDePizza | None = None  # piedra o molde, en las pizzas

    @property
    def unidades(self) -> float:
        return self.mitades / 2


def sumar_por_producto(
    vendidos: Sequence[ItemsVendidos], nombres: dict[int, tuple[str, Categoria]]
) -> list[LineaDeResumen]:
    """Junta los ítems vendidos en una línea por producto y forma, de más a menos vendido.

    Regla pura (sin base de datos). nombres: {id: (nombre actual, categoría)}.
    Las pizzas van separadas por forma (piedra o molde). El miti miti cuenta media pizza
    de cada gusto, y su importe se reparte por mitades. Los ítems libres se juntan por nombre.
    """
    # La clave: (id del producto, forma), o el nombre en los ítems libres.
    type Clave = tuple[int, FormaDePizza | None] | str
    mitades: dict[Clave, int] = {}
    importes: dict[Clave, int] = {}

    def sumar(clave: Clave, cuantas_mitades: int, importe: int) -> None:
        mitades[clave] = mitades.get(clave, 0) + cuantas_mitades
        importes[clave] = importes.get(clave, 0) + importe

    for fila in vendidos:
        if fila.tipo is TipoDeItem.PRODUCTO and fila.producto_id is not None:
            sumar((fila.producto_id, fila.forma), 2 * fila.cantidad, fila.importe)
        elif (
            fila.tipo is TipoDeItem.MITI_MITI
            and fila.producto_id is not None
            and fila.segundo_producto_id is not None
        ):
            mitad_del_importe = fila.importe // 2
            # Si el importe fuera impar, el peso que sobra va a la primera mitad.
            sumar((fila.producto_id, fila.forma), fila.cantidad, fila.importe - mitad_del_importe)
            sumar((fila.segundo_producto_id, fila.forma), fila.cantidad, mitad_del_importe)
        else:  # ítem libre
            sumar(fila.nombre, 2 * fila.cantidad, fila.importe)

    lineas = []
    for clave, cuantas in mitades.items():
        if isinstance(clave, tuple):
            producto_id, forma = clave
            nombre, categoria = nombres[producto_id]
            lineas.append(
                LineaDeResumen(producto_id, nombre, categoria, cuantas, importes[clave], forma)
            )
        else:
            lineas.append(LineaDeResumen(None, clave, None, cuantas, importes[clave]))
    # Con la misma cantidad, por nombre y después por forma (primero piedra).
    return sorted(
        lineas, key=lambda linea: (-linea.mitades, linea.nombre.lower(), linea.forma or "")
    )


def resumen_por_producto(desde: date | None, hasta: date | None) -> list[LineaDeResumen]:
    """Cuánto se vendió de cada producto entre esos días (de Argentina, incluidos).

    Sin las ventas anuladas. Los productos aparecen con su nombre actual.
    """
    vendidos = ventas.items_vendidos(*limites(desde, hasta))
    ids = {
        producto_id
        for fila in vendidos
        for producto_id in (fila.producto_id, fila.segundo_producto_id)
        if producto_id is not None
    }
    encontrados = productos.buscar_varios_por_id(ids)
    nombres = {id_: (p.nombre, p.categoria) for id_, p in encontrados.items()}
    return sumar_por_producto(vendidos, nombres)
