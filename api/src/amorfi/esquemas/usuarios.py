"""La forma de los datos de la administración de usuarios: lo que entra y lo que sale."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from amorfi.modelos import Rol
from amorfi.servicios.usuarios import LARGO_MAXIMO_CONTRASENA, LARGO_MINIMO_CONTRASENA

# Texto al que se le sacan los espacios de los bordes antes de validarlo.
# A la contraseña NO: los espacios son parte de ella.
type TextoSinEspaciosEnLosBordes = Annotated[str, StringConstraints(strip_whitespace=True)]


class DatosDeUsuarioNuevo(BaseModel):
    """Lo que manda el front para crear un usuario."""

    # extra="forbid": se rechazan los campos que no esperamos.
    model_config = ConfigDict(extra="forbid")

    # Solo letras sin acentos, números, punto, guion y guion bajo: sin espacios ni
    # símbolos raros, para que sea fácil de escribir en cualquier teclado.
    nombre_usuario: TextoSinEspaciosEnLosBordes = Field(
        min_length=1, max_length=50, pattern=r"^[A-Za-z0-9._-]+$"
    )
    nombre: TextoSinEspaciosEnLosBordes = Field(min_length=1, max_length=100)
    contrasena: str = Field(min_length=LARGO_MINIMO_CONTRASENA, max_length=LARGO_MAXIMO_CONTRASENA)
    rol: Rol


class UsuarioDetalle(BaseModel):
    """Lo que ve un administrador de cada usuario. Nunca incluye el hash."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre_usuario: str
    nombre: str
    rol: Rol
    activo: bool
    creado_en: datetime
