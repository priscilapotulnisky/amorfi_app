"""Configuración de la app según dónde corre: desarrollo, pruebas o producción.

Las claves NUNCA se escriben en el código: se leen de variables de entorno.
Si falta una clave, la app no arranca (mejor no arrancar que arrancar insegura).
"""

import os
from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta

# Una clave secreta de menos de 32 caracteres se puede adivinar por fuerza bruta.
LARGO_MINIMO_CLAVE = 32

# El "driver" con el que SQLAlchemy habla con PostgreSQL.
ESQUEMA_POSTGRES = "postgresql+psycopg://"


class ErrorDeConfiguracion(Exception):
    """Falta una variable de entorno o tiene un valor inválido."""


@dataclass(frozen=True)
class Configuracion:
    """Los valores que Flask lee de la configuración.

    Los nombres en MAYÚSCULAS son los que Flask y sus extensiones esperan
    (SECRET_KEY, TESTING, SQLALCHEMY_DATABASE_URI).
    frozen=True: una vez creada, no se puede modificar por error.
    """

    ENTORNO: str
    SECRET_KEY: str
    SQLALCHEMY_DATABASE_URI: str
    TESTING: bool = False
    # En la nube, la app también sirve el front ya armado (ver front.py).
    SERVIR_FRONT: bool = False

    # --- Sesiones con JWT (flask-jwt-extended). Iguales en todos los entornos. ---
    # Los tokens se firman con SECRET_KEY.

    # Los tokens viajan en cookies, no en el JavaScript de la página.
    JWT_TOKEN_LOCATION: str = "cookies"  # noqa: S105 (no es una clave: dice dónde viajan)
    # El token de acceso dura poco: si alguien lo robara, le serviría 15 minutos.
    JWT_ACCESS_TOKEN_EXPIRES: timedelta = timedelta(minutes=15)
    # El de renovación marca cuánto dura la sesión: un turno. Se cuenta desde el login.
    JWT_REFRESH_TOKEN_EXPIRES: timedelta = timedelta(hours=12)
    # Secure: las cookies solo viajan por HTTPS (los navegadores aceptan localhost).
    JWT_COOKIE_SECURE: bool = True
    # Strict: el navegador no las manda en pedidos que vienen de otros sitios.
    # Ojo al publicar: el front y la API tienen que estar en el mismo sitio
    # (por ejemplo, amorfi.com.ar y api.amorfi.com.ar).
    JWT_COOKIE_SAMESITE: str = "Strict"
    # Protección CSRF: los pedidos que cambian algo tienen que traer además un código
    # en una cabecera, que solo puede leer nuestra propia página.
    JWT_COOKIE_CSRF_PROTECT: bool = True
    # La cookie de acceso solo se manda a la API, y la de renovación solo a las rutas
    # de la sesión (renovar y cerrar): cuantos menos pedidos la lleven, mejor.
    JWT_ACCESS_COOKIE_PATH: str = "/api/"
    JWT_REFRESH_COOKIE_PATH: str = "/api/sesion"
    # Las cookies duran lo mismo que su token (si no, se borrarían al cerrar el navegador).
    JWT_SESSION_COOKIE: bool = False

    # --- Límite de intentos (Flask-Limiter) ---
    # Dónde se cuentan los intentos. "memory://" sirve mientras la API corra en un solo
    # proceso (en la nube: un solo proceso de gunicorn, con varios hilos); con varios
    # procesos habría que pasar a una base compartida (Redis).
    RATELIMIT_STORAGE_URI: str = "memory://"
    # Agrega a la respuesta cuántos intentos quedan y cuánto esperar (Retry-After).
    RATELIMIT_HEADERS_ENABLED: bool = True


def leer_variable_obligatoria(nombre: str) -> str:
    """Lee una variable de entorno; si falta o está vacía, la app no arranca."""
    valor = os.environ.get(nombre, "").strip()
    if not valor:
        raise ErrorDeConfiguracion(
            f"Falta la variable de entorno {nombre}. Copiá .env.ejemplo como .env y completala."
        )
    return valor


def leer_clave_secreta(exigir_largo: bool) -> str:
    """Lee SECRET_KEY y, si se pide, controla que sea larga."""
    clave = leer_variable_obligatoria("SECRET_KEY")
    if exigir_largo and len(clave) < LARGO_MINIMO_CLAVE:
        raise ErrorDeConfiguracion(
            f"SECRET_KEY es muy corta: tiene que tener al menos {LARGO_MINIMO_CLAVE} caracteres."
        )
    return clave


def leer_url_base_de_datos(nombre: str) -> str:
    """Lee la dirección de la base de datos y la deja lista para SQLAlchemy.

    Los servicios en la nube suelen darla como "postgres://..." o "postgresql://...";
    acá se le indica a SQLAlchemy que use el driver psycopg.
    """
    url = leer_variable_obligatoria(nombre)
    for prefijo in ("postgres://", "postgresql://"):
        if url.startswith(prefijo):
            url = ESQUEMA_POSTGRES + url.removeprefix(prefijo)
    if not url.startswith(ESQUEMA_POSTGRES):
        raise ErrorDeConfiguracion(f"{nombre} tiene que ser una dirección de PostgreSQL.")
    return url


def configuracion_desarrollo() -> Configuracion:
    """Para trabajar en la compu. Pide la clave, pero no controla su largo."""
    return Configuracion(
        ENTORNO="desarrollo",
        SECRET_KEY=leer_clave_secreta(exigir_largo=False),
        SQLALCHEMY_DATABASE_URI=leer_url_base_de_datos("DATABASE_URL"),
    )


def configuracion_pruebas() -> Configuracion:
    """Para pytest. Usa una clave fija que no sirve para nada real y su propia base."""
    url = leer_url_base_de_datos("DATABASE_URL_PRUEBAS")
    # Protección: las pruebas borran datos. Si por error apuntara a la base de
    # desarrollo (o peor, a la de producción), se perdería todo.
    if "prueba" not in url.rsplit("/", 1)[-1]:
        raise ErrorDeConfiguracion(
            "DATABASE_URL_PRUEBAS tiene que apuntar a una base con 'prueba' en el nombre."
        )
    return Configuracion(
        ENTORNO="pruebas",
        # A propósito escrita acá: solo firma datos de prueba que se tiran al terminar.
        SECRET_KEY="clave-solo-para-pruebas-no-usar-en-ningun-otro-lado",  # noqa: S106
        SQLALCHEMY_DATABASE_URI=url,
        TESTING=True,
    )


def configuracion_produccion() -> Configuracion:
    """Para la nube. Es la más exigente: la clave tiene que ser larga."""
    return Configuracion(
        ENTORNO="produccion",
        SECRET_KEY=leer_clave_secreta(exigir_largo=True),
        SQLALCHEMY_DATABASE_URI=leer_url_base_de_datos("DATABASE_URL"),
        SERVIR_FRONT=True,
    )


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
