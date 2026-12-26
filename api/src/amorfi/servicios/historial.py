"""Casos de uso del historial: las ventas y las cajas de días anteriores."""

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone

from amorfi.modelos import Venta
from amorfi.repositorios import cajas, ventas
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


def listar_ventas(filtros: FiltrosDeVentas) -> Pagina[Venta]:
    """Las ventas que cumplen los filtros, de la más nueva a la más vieja, de a páginas.

    Las fechas son días de Argentina: "hasta" incluye todo ese día.
    """
    desde = comienzo_del_dia(filtros.desde) if filtros.desde else None
    hasta = comienzo_del_dia(filtros.hasta + timedelta(days=1)) if filtros.hasta else None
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
