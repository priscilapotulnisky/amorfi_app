"""La forma de los filtros del historial (llegan como parámetros de la dirección)."""

from datetime import date

from pydantic import BaseModel, ConfigDict, Field, model_validator

# Los parámetros de la dirección llegan como texto: estos esquemas no son "strict",
# para poder convertir "2" en 2 o "2026-12-01" en una fecha. Igual se controlan los
# rangos, y un valor que no se puede convertir se rechaza.


class Paginado(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pagina: int = Field(1, ge=1, le=100_000)
    por_pagina: int = Field(50, ge=1, le=100)


class FiltrosDeVentasConsulta(Paginado):
    desde: date | None = None  # incluido (día de Argentina)
    hasta: date | None = None  # incluido
    caja_id: int | None = Field(None, gt=0)
    incluir_anuladas: bool = True

    @model_validator(mode="after")
    def controlar_las_fechas(self) -> "FiltrosDeVentasConsulta":
        if self.desde and self.hasta and self.desde > self.hasta:
            raise ValueError("'desde' no puede ser posterior a 'hasta'.")
        return self


def pagina_json(
    elementos: list[dict[str, object]], total: int, pagina: int, por_pagina: int
) -> dict[str, object]:
    """Una página de resultados con los datos para armar el paginado en el front."""
    return {"resultados": elementos, "total": total, "pagina": pagina, "por_pagina": por_pagina}
