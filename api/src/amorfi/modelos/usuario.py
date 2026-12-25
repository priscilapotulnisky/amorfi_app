"""La tabla de usuarios: quién puede entrar a la app y con qué rol."""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, Enum, String, func
from sqlalchemy.orm import Mapped, mapped_column

from amorfi.extensiones import Base


class Rol(StrEnum):
    """Los roles posibles. Lista cerrada: la base rechaza cualquier otro valor."""

    ADMINISTRADOR = "administrador"
    EMPLEADO = "empleado"


class Usuario(Base):
    """Una persona que usa la app (administrador o empleado)."""

    __tablename__ = "usuarios"
    __table_args__ = (
        # Seguro en la propia base: el nombre de usuario siempre en minúsculas,
        # para que "Priscila" y "priscila" no puedan ser dos usuarios distintos.
        CheckConstraint(
            "nombre_usuario = lower(nombre_usuario)", name="nombre_usuario_en_minusculas"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    # Con el que se entra. Único: no puede haber dos iguales.
    nombre_usuario: Mapped[str] = mapped_column(String(50), unique=True)

    # El que se muestra en la app (ej.: "Priscila").
    nombre: Mapped[str] = mapped_column(String(100))

    # El hash de Argon2. La contraseña en texto plano nunca se guarda.
    hash_contrasena: Mapped[str] = mapped_column(String(255))

    # Se guarda como texto ("administrador" / "empleado") con un control que
    # rechaza cualquier otro valor. No se usa el tipo ENUM propio de PostgreSQL
    # porque es más incómodo de cambiar después con migraciones.
    rol: Mapped[Rol] = mapped_column(
        Enum(
            Rol,
            name="rol",
            native_enum=False,
            create_constraint=True,
            values_callable=lambda roles: [rol.value for rol in roles],
        )
    )

    # Los usuarios no se borran: se desactivan (para no romper el historial de ventas).
    activo: Mapped[bool] = mapped_column(default=True, server_default="true")

    # Aumenta cada vez que cambia la contraseña. Viaja dentro de los tokens: un token
    # con un número viejo es de antes del cambio y ya no sirve.
    version_de_credenciales: Mapped[int] = mapped_column(default=0, server_default="0")

    # Lo completa la base al crear el usuario, con zona horaria.
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self) -> str:
        # Para depurar. A propósito no incluye el hash de la contraseña.
        return f"<Usuario {self.nombre_usuario} ({self.rol})>"
