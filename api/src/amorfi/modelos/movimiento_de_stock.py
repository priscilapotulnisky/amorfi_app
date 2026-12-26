"""La tabla de movimientos de stock: cada entrada o salida de un producto.

El stock de un producto no se guarda como un número que se edita: es la suma de sus
movimientos. Así queda siempre el registro de por qué cambió (y quién lo hizo).
"""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column

from amorfi.extensiones import Base
from amorfi.modelos.venta import enum_como_texto


class TipoDeMovimiento(StrEnum):
    PRODUCCION = "produccion"  # suma: lo que se cocinó
    VENTA = "venta"  # resta: lo que se vendió
    ANULACION = "anulacion"  # suma: devuelve lo que restó una venta anulada


class MovimientoDeStock(Base):
    """Una entrada (cantidad positiva) o salida (negativa) de un producto."""

    __tablename__ = "movimientos_de_stock"
    __table_args__ = (
        CheckConstraint("cantidad <> 0", name="cantidad_no_cero"),
        # Solo la venta resta; la producción y la anulación suman.
        CheckConstraint("(tipo = 'venta') = (cantidad < 0)", name="signo_segun_tipo"),
        # La venta y la anulación dicen de qué venta son; la producción, no.
        CheckConstraint("(tipo = 'produccion') = (venta_id IS NULL)", name="venta_segun_tipo"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Con índice: el stock de un producto es la suma de sus movimientos.
    producto_id: Mapped[int] = mapped_column(ForeignKey("productos.id"), index=True)
    tipo: Mapped[TipoDeMovimiento] = mapped_column(
        enum_como_texto(TipoDeMovimiento, "tipo_de_movimiento")
    )
    cantidad: Mapped[int]

    # De qué venta salió (o a qué venta anulada corresponde). Vacío en la producción.
    venta_id: Mapped[int | None] = mapped_column(ForeignKey("ventas.id"), index=True)

    # Quién lo hizo: quien cargó la producción, vendió o anuló.
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))

    def __repr__(self) -> str:
        return f"<MovimientoDeStock {self.tipo} {self.cantidad} del producto {self.producto_id}>"
