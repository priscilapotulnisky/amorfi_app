"""Lectura de los datos iniciales (la carta), que están en archivos JSON en datos/.

Se usan una sola vez, con los comandos de carga. Al leerlos se validan con Pydantic:
si el archivo tiene un error (un precio en texto, una categoría que no existe...),
el comando falla con un mensaje claro antes de cargar nada.
"""

from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from amorfi.esquemas.comun import Precio
from amorfi.modelos import Categoria
from amorfi.servicios.productos import DatosDeProducto

CARPETA_DATOS = Path(__file__).parent / "datos"
RUTA_CARTA = CARPETA_DATOS / "carta.json"


class ProductoDeLaCarta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str = Field(min_length=1, max_length=100)
    categoria: Categoria
    precio_efectivo: Precio
    precio_transferencia: Precio
    descripcion: str | None = Field(default=None, max_length=300)


class ArchivoDeCarta(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nota: str
    productos: list[ProductoDeLaCarta]


def leer_carta(ruta: Path = RUTA_CARTA) -> list[DatosDeProducto]:
    """Lee y valida la carta. Lanza pydantic.ValidationError si el archivo tiene errores."""
    archivo = ArchivoDeCarta.model_validate_json(ruta.read_text(encoding="utf-8"))
    return [DatosDeProducto(**producto.model_dump()) for producto in archivo.productos]
