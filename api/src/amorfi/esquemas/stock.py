"""La forma de los datos de stock, producción y salidas: lo que entra y lo que sale."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from amorfi.esquemas.comun import Cantidad, Identificador, TextoSinEspaciosEnLosBordes
from amorfi.modelos import Categoria, MotivoDeSalida


class ItemDeProduccionNuevo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    producto_id: Identificador
    cantidad: Cantidad


class DatosDeProduccion(BaseModel):
    """Lo que se cocinó: ej. {"items": [{"producto_id": 3, "cantidad": 20}, ...]}."""

    model_config = ConfigDict(extra="forbid")

    items: list[ItemDeProduccionNuevo] = Field(min_length=1, max_length=100)


class DatosDeSalidaNueva(BaseModel):
    """Lo que sale sin venderse: ej. {"items": [...], "motivo": "regalo", "nota": "a Juan"}."""

    model_config = ConfigDict(extra="forbid")

    items: list[ItemDeProduccionNuevo] = Field(min_length=1, max_length=100)
    motivo: MotivoDeSalida
    nota: TextoSinEspaciosEnLosBordes | None = Field(default=None, max_length=200)


class ItemDeSalidaDetalle(BaseModel):
    producto_id: int
    nombre: str
    categoria: Categoria
    cantidad: int


class SalidaDetalle(BaseModel):
    id: int
    creado_en: datetime
    usuario_id: int
    usuario: str  # el nombre de quien la cargó
    motivo: MotivoDeSalida
    nota: str | None
    items: list[ItemDeSalidaDetalle]
    anulado: bool
    anulado_en: datetime | None
    anulado_por_id: int | None


class StockDetalle(BaseModel):
    producto_id: int
    nombre: str
    categoria: Categoria
    cantidad: int
