"""La forma de los filtros del historial (llegan como parámetros de la dirección)."""

from datetime import date
from typing import Self

from pydantic import BaseModel, ConfigDict, Field, model_validator

from amorfi.modelos import Categoria, FormaDePizza

# Los parámetros de la dirección llegan como texto: estos esquemas no son "strict",
# para poder convertir "2" en 2 o "2026-12-01" en una fecha. Igual se controlan los
# rangos, y un valor que no se puede convertir se rechaza.


class Paginado(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pagina: int = Field(1, ge=1, le=100_000)
    por_pagina: int = Field(50, ge=1, le=100)


class RangoDeFechas(BaseModel):
    """Días de Argentina, los dos incluidos. Los dos son opcionales."""

    model_config = ConfigDict(extra="forbid")

    desde: date | None = None
    hasta: date | None = None

    @model_validator(mode="after")
    def controlar_las_fechas(self) -> Self:
        if self.desde and self.hasta and self.desde > self.hasta:
            raise ValueError("'desde' no puede ser posterior a 'hasta'.")
        return self


class FiltrosDeVentasConsulta(Paginado, RangoDeFechas):
    caja_id: int | None = Field(None, gt=0)
    incluir_anuladas: bool = True


class LineaDeResumenDetalle(BaseModel):
    producto_id: int | None  # vacío en los ítems libres
    nombre: str
    categoria: Categoria | None  # vacía en los ítems libres
    forma: FormaDePizza | None  # piedra o molde, en las pizzas
    unidades: float  # puede terminar en ,5 por el miti miti
    importe: int


def pagina_json(
    elementos: list[dict[str, object]], total: int, pagina: int, por_pagina: int
) -> dict[str, object]:
    """Una página de resultados con los datos para armar el paginado en el front."""
    return {"resultados": elementos, "total": total, "pagina": pagina, "por_pagina": por_pagina}
