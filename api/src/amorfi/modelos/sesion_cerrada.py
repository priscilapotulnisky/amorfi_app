"""La tabla de sesiones cerradas: las que ya no sirven aunque sus tokens no hayan vencido."""

from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from amorfi.extensiones import Base


class SesionCerrada(Base):
    """Una sesión que se cerró antes de vencer.

    Cada inicio de sesión tiene un identificador propio que viaja dentro de sus dos
    tokens (el de acceso y el de renovación). Anotarlo acá invalida los dos a la vez.
    """

    __tablename__ = "sesiones_cerradas"

    # El identificador de la sesión (el mismo que va dentro de los tokens).
    id_sesion: Mapped[str] = mapped_column(String(32), primary_key=True)

    # De quién era la sesión.
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))

    # Cuándo se cerró.
    cerrada_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Cuándo vencía de todos modos. Pasada esa fecha, la fila ya no hace falta
    # (el token vencido se rechaza solo) y se puede borrar para no acumular datos.
    vencia_en: Mapped[datetime] = mapped_column(DateTime(timezone=True))
