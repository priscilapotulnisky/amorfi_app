"""La tabla de productos: lo que se vende, con sus precios."""

from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, Enum, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from amorfi.extensiones import Base


class Categoria(StrEnum):
    """Las categorías posibles. Sirven para agrupar y para las reglas de precio
    (por ejemplo, la docena y las promos 7 y 8 solo llevan empanadas comunes)."""

    PIZZA = "pizza"
    EMPANADA_COMUN = "empanada_comun"
    EMPANADA_ESPECIAL = "empanada_especial"
    FATAY = "fatay"
    POSTRE = "postre"
    # Productos fijos que no están en la carta (bebidas, etc.).
    OTRO = "otro"


class Producto(Base):
    """Un producto del catálogo, con su precio en efectivo y por transferencia."""

    __tablename__ = "productos"
    __table_args__ = (
        # El nombre no se repite dentro de una categoría. Entre categorías sí puede:
        # hay pizza y empanada de Roquefort, de Calabresa, de Espinaca...
        UniqueConstraint("categoria", "nombre", name="uq_productos_categoria_nombre"),
        CheckConstraint("precio_efectivo > 0", name="precio_efectivo_positivo"),
        CheckConstraint("precio_transferencia > 0", name="precio_transferencia_positivo"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    nombre: Mapped[str] = mapped_column(String(100))

    # Los ingredientes, como en la carta. Opcional.
    descripcion: Mapped[str | None] = mapped_column(String(300))

    # Como el rol de los usuarios: texto con un control que rechaza otros valores.
    categoria: Mapped[Categoria] = mapped_column(
        Enum(
            Categoria,
            name="categoria",
            native_enum=False,
            create_constraint=True,
            values_callable=lambda categorias: [categoria.value for categoria in categorias],
        )
    )

    # En pesos enteros: no se usan centavos, y así no hay problemas de redondeo.
    precio_efectivo: Mapped[int]
    precio_transferencia: Mapped[int]

    # Los productos no se borran: se desactivan (para no romper el historial de ventas).
    activo: Mapped[bool] = mapped_column(default=True, server_default="true")

    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    def __repr__(self) -> str:
        return f"<Producto {self.nombre} ({self.categoria})>"
