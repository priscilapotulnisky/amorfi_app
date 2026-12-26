"""Las tablas de promos: qué promos hay, qué lleva cada una y cuáles entraron en cada venta."""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from amorfi.extensiones import Base
from amorfi.modelos.producto import Categoria, Producto
from amorfi.modelos.venta import Venta, enum_como_texto


class Promo(Base):
    """Una promo, con su precio en efectivo y por transferencia."""

    __tablename__ = "promos"
    __table_args__ = (
        CheckConstraint("precio_efectivo > 0", name="precio_efectivo_positivo"),
        CheckConstraint(
            "precio_transferencia IS NULL OR precio_transferencia > 0",
            name="precio_transferencia_positivo",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100), unique=True)

    precio_efectivo: Mapped[int]
    # Vacío = la promo no vale por transferencia (como la docena).
    precio_transferencia: Mapped[int | None]

    # Las promos no se borran: se desactivan (las ventas guardan cuáles se aplicaron).
    activo: Mapped[bool] = mapped_column(default=True, server_default="true")
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    componentes: Mapped[list["ComponenteDePromo"]] = relationship(
        back_populates="promo", cascade="all, delete-orphan", order_by="ComponenteDePromo.id"
    )

    def __repr__(self) -> str:
        return f"<Promo {self.nombre}>"


class ComponenteDePromo(Base):
    """Algo que lleva una promo: un producto puntual, o cualquiera de una categoría.

    Ej.: "2 Muzzarella" (producto) o "6 empanadas comunes" (categoría, gustos mezclados).
    """

    __tablename__ = "componentes_de_promo"
    __table_args__ = (
        CheckConstraint("cantidad > 0", name="cantidad_positiva"),
        # O un producto o una categoría: nunca los dos, nunca ninguno.
        CheckConstraint(
            "(producto_id IS NULL) <> (categoria IS NULL)", name="producto_o_categoria"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    promo_id: Mapped[int] = mapped_column(ForeignKey("promos.id"), index=True)

    producto_id: Mapped[int | None] = mapped_column(ForeignKey("productos.id"))
    categoria: Mapped[Categoria | None] = mapped_column(
        enum_como_texto(Categoria, "categoria_de_componente")
    )
    cantidad: Mapped[int]

    promo: Mapped[Promo] = relationship(back_populates="componentes")
    # El producto (para mostrar su nombre). Vacío si el componente es una categoría.
    producto: Mapped[Producto | None] = relationship()


class PromoAplicada(Base):
    """Una promo que entró en una venta: cuántas veces y cuánto se ahorró.

    Guarda el nombre del momento, como los ítems de venta.
    """

    __tablename__ = "promos_aplicadas"
    __table_args__ = (
        CheckConstraint("veces > 0", name="veces_positiva"),
        CheckConstraint("ahorro > 0", name="ahorro_positivo"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    venta_id: Mapped[int] = mapped_column(ForeignKey("ventas.id"), index=True)
    promo_id: Mapped[int] = mapped_column(ForeignKey("promos.id"))

    nombre: Mapped[str] = mapped_column(String(100))
    veces: Mapped[int]
    ahorro: Mapped[int]

    venta: Mapped[Venta] = relationship(back_populates="promos_aplicadas")
