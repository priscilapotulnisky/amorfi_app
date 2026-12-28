"""La tabla de salidas de stock: lo que sale sin ser una venta (un regalo, lo que come el
personal).

Una salida resta del stock con sus movimientos (uno por producto, de tipo "salida"), pero
no es una venta: no tiene precio ni toca la caja. No se borra: se anula, y la anulación
devuelve las unidades (movimientos de tipo "devolucion").
"""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from amorfi.extensiones import Base
from amorfi.modelos.movimiento_de_stock import MovimientoDeStock
from amorfi.modelos.usuario import Usuario
from amorfi.modelos.venta import enum_como_texto


class MotivoDeSalida(StrEnum):
    REGALO = "regalo"  # una cortesía a un cliente
    CONSUMO_PERSONAL = "consumo_personal"  # lo que come el equipo en el turno


class SalidaDeStock(Base):
    """Unidades que salen del stock sin venderse, con su motivo."""

    __tablename__ = "salidas_de_stock"
    __table_args__ = (
        CheckConstraint(
            "(anulado_en IS NULL) = (anulado_por_id IS NULL)", name="anulacion_completa"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    # Con índice: la lista de salidas se pide por día.
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    # Quién la cargó (para mostrar su nombre en la lista).
    usuario: Mapped[Usuario] = relationship(foreign_keys=[usuario_id])

    motivo: Mapped[MotivoDeSalida] = mapped_column(
        enum_como_texto(MotivoDeSalida, "motivo_de_salida")
    )
    # Opcional: para quién o por qué (ej.: "a Juan, por la demora").
    nota: Mapped[str | None] = mapped_column(String(200))

    # Vacíos mientras la salida esté vigente.
    anulado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    anulado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))

    # Sus movimientos de stock: lo que restó (y, si se anuló, lo que devolvió).
    movimientos: Mapped[list[MovimientoDeStock]] = relationship(order_by=MovimientoDeStock.id)

    @property
    def anulado(self) -> bool:
        return self.anulado_en is not None

    def __repr__(self) -> str:
        return f"<SalidaDeStock {self.id} {self.motivo}>"
