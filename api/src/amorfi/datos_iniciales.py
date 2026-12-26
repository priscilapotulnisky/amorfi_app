"""Lectura de los datos iniciales (la carta y las promos), en archivos JSON en datos/.

Se usan una sola vez, con los comandos de carga. Al leerlos se validan con Pydantic:
si el archivo tiene un error (un precio en texto, una categoría que no existe...),
el comando falla con un mensaje claro antes de cargar nada.
"""

from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from amorfi.esquemas.comun import Cantidad, Precio
from amorfi.modelos import Categoria
from amorfi.servicios.catalogo_de_promos import DatosDeComponente, DatosDePromo
from amorfi.servicios.productos import DatosDeProducto

CARPETA_DATOS = Path(__file__).parent / "datos"
RUTA_CARTA = CARPETA_DATOS / "carta.json"
RUTA_PROMOS = CARPETA_DATOS / "promos.json"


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


class ComponenteProducto(BaseModel):
    """Un producto puntual, por su nombre en la carta (por defecto, una pizza)."""

    model_config = ConfigDict(extra="forbid")

    producto: str = Field(min_length=1)
    categoria: Categoria = Categoria.PIZZA
    cantidad: Cantidad = 1


class ComponenteEmpanadasComunes(BaseModel):
    """Empanadas comunes de cualquier gusto."""

    model_config = ConfigDict(extra="forbid")

    empanadas_comunes: Cantidad


class PromoDelArchivo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre: str = Field(min_length=1, max_length=100)
    precio_efectivo: Precio
    precio_transferencia: Precio | None
    componentes: list[ComponenteProducto | ComponenteEmpanadasComunes] = Field(min_length=1)


class ArchivoDePromos(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nota: str
    promos: list[PromoDelArchivo]


def a_datos_de_componente(
    componente: ComponenteProducto | ComponenteEmpanadasComunes,
) -> DatosDeComponente:
    if isinstance(componente, ComponenteProducto):
        return DatosDeComponente(componente.categoria, componente.cantidad, componente.producto)
    return DatosDeComponente(Categoria.EMPANADA_COMUN, componente.empanadas_comunes)


def leer_promos(ruta: Path = RUTA_PROMOS) -> list[DatosDePromo]:
    """Lee y valida las promos. Lanza pydantic.ValidationError si el archivo tiene errores."""
    archivo = ArchivoDePromos.model_validate_json(ruta.read_text(encoding="utf-8"))
    return [
        DatosDePromo(
            nombre=promo.nombre,
            precio_efectivo=promo.precio_efectivo,
            precio_transferencia=promo.precio_transferencia,
            componentes=[a_datos_de_componente(c) for c in promo.componentes],
        )
        for promo in archivo.promos
    ]
