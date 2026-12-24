"""Configuración de la app según dónde corre: desarrollo, pruebas o producción.

Las claves NUNCA se escriben en el código: se leen de variables de entorno.
Si falta una clave, la app no arranca (mejor no arrancar que arrancar insegura).
"""

import os
from collections.abc import Callable
from dataclasses import dataclass

# Una clave secreta de menos de 32 caracteres se puede adivinar por fuerza bruta.
LARGO_MINIMO_CLAVE = 32


class ErrorDeConfiguracion(Exception):
    """Falta una variable de entorno o tiene un valor inválido."""


@dataclass(frozen=True)
class Configuracion:
    """Los valores que Flask lee de la configuración.

    Los nombres en MAYÚSCULAS son los que Flask espera (SECRET_KEY, TESTING).
    frozen=True: una vez creada, no se puede modificar por error.
    """

    ENTORNO: str
    SECRET_KEY: str
    TESTING: bool = False


def leer_clave_secreta(exigir_largo: bool) -> str:
    """Lee SECRET_KEY de las variables de entorno y la valida."""
    clave = os.environ.get("SECRET_KEY", "").strip()
    if not clave:
        raise ErrorDeConfiguracion(
            "Falta la variable de entorno SECRET_KEY. Copiá .env.ejemplo como .env y completala."
        )
    if exigir_largo and len(clave) < LARGO_MINIMO_CLAVE:
        raise ErrorDeConfiguracion(
            f"SECRET_KEY es muy corta: tiene que tener al menos {LARGO_MINIMO_CLAVE} caracteres."
        )
    return clave


def configuracion_desarrollo() -> Configuracion:
    """Para trabajar en la compu. Pide la clave, pero no controla su largo."""
    return Configuracion(ENTORNO="desarrollo", SECRET_KEY=leer_clave_secreta(exigir_largo=False))


def configuracion_pruebas() -> Configuracion:
    """Para pytest. Usa una clave fija que no sirve para nada real."""
    return Configuracion(
        ENTORNO="pruebas",
        # A propósito escrita acá: solo firma datos de prueba que se tiran al terminar.
        SECRET_KEY="clave-solo-para-pruebas-no-usar-en-ningun-otro-lado",  # noqa: S106
        TESTING=True,
    )


def configuracion_produccion() -> Configuracion:
    """Para la nube. Es la más exigente: la clave tiene que ser larga."""
    return Configuracion(ENTORNO="produccion", SECRET_KEY=leer_clave_secreta(exigir_largo=True))


CONFIGURACIONES: dict[str, Callable[[], Configuracion]] = {
    "desarrollo": configuracion_desarrollo,
    "pruebas": configuracion_pruebas,
    "produccion": configuracion_produccion,
}


def obtener_configuracion(entorno: str) -> Configuracion:
    """Devuelve la configuración del entorno pedido ("desarrollo", "pruebas" o "produccion")."""
    try:
        crear_configuracion = CONFIGURACIONES[entorno]
    except KeyError:
        opciones = ", ".join(CONFIGURACIONES)
        raise ErrorDeConfiguracion(
            f"Entorno desconocido: {entorno!r}. Opciones: {opciones}."
        ) from None
    return crear_configuracion()
