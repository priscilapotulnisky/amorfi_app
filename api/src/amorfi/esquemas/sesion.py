"""La forma de los datos del inicio de sesión: lo que entra y lo que sale."""

from pydantic import BaseModel, ConfigDict, Field

from amorfi.modelos import Rol
from amorfi.servicios.usuarios import LARGO_MAXIMO_CONTRASENA


class DatosDeInicioDeSesion(BaseModel):
    """Lo que manda el front para entrar."""

    # extra="forbid": si llega un campo que no esperamos, se rechaza el pedido.
    model_config = ConfigDict(extra="forbid")

    nombre_usuario: str = Field(min_length=1, max_length=50)
    # Acá no se exige el mínimo de 12: si la contraseña es corta, simplemente no va a
    # coincidir. El máximo sí, para no hacer trabajar a Argon2 con textos enormes.
    contrasena: str = Field(min_length=1, max_length=LARGO_MAXIMO_CONTRASENA)


class UsuarioEnSesion(BaseModel):
    """Lo que la API devuelve sobre quien inició sesión. Nunca incluye el hash."""

    # from_attributes=True: se puede armar directo desde un modelo Usuario.
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre_usuario: str
    nombre: str
    rol: Rol
