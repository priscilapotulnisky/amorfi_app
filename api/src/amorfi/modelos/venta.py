"""Las tablas de ventas: la venta (el encabezado) y sus ítems."""

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from amorfi.extensiones import Base
from amorfi.modelos.medio_de_pago import MedioDePrecios

if TYPE_CHECKING:
    # Solo para mypy: evita que los dos archivos se importen entre sí al correr.
    from amorfi.modelos.promo import PromoAplicada


def enum_como_texto(clase: type[StrEnum], nombre: str) -> Enum:
    """Una lista cerrada guardada como texto, con un control que rechaza otros valores."""
    return Enum(
        clase,
        name=nombre,
        native_enum=False,
        create_constraint=True,
        values_callable=lambda valores: [valor.value for valor in valores],
    )


class TipoDeItem(StrEnum):
    PRODUCTO = "producto"  # un producto del catálogo
    MITI_MITI = "miti_miti"  # mitad de una pizza y mitad de otra
    LIBRE = "libre"  # nombre y precio escritos a mano (ej.: "Baño")


class FormaDePizza(StrEnum):
    """Cómo se hace una pizza. Mismo precio de las dos formas."""

    PIEDRA = "piedra"
    MOLDE = "molde"


class Venta(Base):
    """Una venta. Nunca se borra: si hubo un error, se anula."""

    __tablename__ = "ventas"
    __table_args__ = (
        # Reglas en la propia base: aunque el código tuviera un error, no se guarda
        # una venta con las cuentas mal hechas.
        CheckConstraint("subtotal >= 0", name="subtotal_no_negativo"),
        CheckConstraint("descuento_promos >= 0", name="descuento_promos_no_negativo"),
        CheckConstraint("descuento >= 0", name="descuento_no_negativo"),
        CheckConstraint("total >= 0", name="total_no_negativo"),
        CheckConstraint("total = subtotal - descuento_promos - descuento", name="total_cuadra"),
        CheckConstraint("pagado_efectivo >= 0", name="pagado_efectivo_no_negativo"),
        CheckConstraint("pagado_transferencia >= 0", name="pagado_transferencia_no_negativo"),
        CheckConstraint("pagado_credito >= 0", name="pagado_credito_no_negativo"),
        CheckConstraint(
            "pagado_efectivo + pagado_transferencia + pagado_credito = total", name="pagos_cuadran"
        ),
        # Lo que se paga con crédito va siempre con los precios de crédito.
        CheckConstraint(
            "pagado_credito = 0 OR medio_de_precios = 'credito'",
            name="credito_con_precios_de_credito",
        ),
        # Anulada en y anulada por van juntos: o están los dos o ninguno.
        CheckConstraint(
            "(anulada_en IS NULL) = (anulada_por_id IS NULL)", name="anulacion_completa"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    # Con índice: el historial y la caja van a buscar ventas por fecha.
    creada_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )

    # Quién la cargó.
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))

    # La caja (la jornada) en la que se hizo: sin caja abierta no se vende.
    caja_id: Mapped[int] = mapped_column(ForeignKey("cajas.id"), index=True)

    # Con qué precios de la carta se cobró (efectivo, transferencia o crédito).
    medio_de_precios: Mapped[MedioDePrecios] = mapped_column(
        enum_como_texto(MedioDePrecios, "medio_de_precios")
    )

    # Las cuentas, en pesos: total = subtotal - descuento de promos - descuento manual.
    subtotal: Mapped[int]
    # Lo descuentan las promos (etapa 5). Hasta entonces, siempre 0.
    descuento_promos: Mapped[int] = mapped_column(default=0, server_default="0")
    descuento: Mapped[int] = mapped_column(default=0, server_default="0")
    total: Mapped[int]

    # Cómo se pagó. Las tres partes suman el total. Lo del crédito entra a Mercado Pago.
    pagado_efectivo: Mapped[int]
    pagado_transferencia: Mapped[int]
    pagado_credito: Mapped[int] = mapped_column(default=0, server_default="0")

    cliente: Mapped[str | None] = mapped_column(String(100))
    nota: Mapped[str | None] = mapped_column(String(300))

    # Vacíos mientras la venta esté vigente.
    anulada_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    anulada_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))

    # Los ítems de la venta, en el orden en que se cargaron. Se guardan junto con ella.
    items: Mapped[list["ItemDeVenta"]] = relationship(
        back_populates="venta", cascade="all, delete-orphan", order_by="ItemDeVenta.id"
    )

    # Las promos que entraron en la venta (etapa 5).
    promos_aplicadas: Mapped[list["PromoAplicada"]] = relationship(
        back_populates="venta", cascade="all, delete-orphan", order_by="PromoAplicada.id"
    )

    @property
    def anulada(self) -> bool:
        return self.anulada_en is not None

    def __repr__(self) -> str:
        return f"<Venta {self.id} ${self.total}>"


class ItemDeVenta(Base):
    """Un renglón de una venta. Guarda el nombre y el precio del momento de la venta."""

    __tablename__ = "items_de_venta"
    __table_args__ = (
        CheckConstraint("cantidad > 0", name="cantidad_positiva"),
        CheckConstraint("precio_unitario >= 0", name="precio_unitario_no_negativo"),
        CheckConstraint("subtotal = precio_unitario * cantidad", name="subtotal_cuadra"),
        # Cada tipo de ítem tiene los productos que le corresponden.
        CheckConstraint(
            "(tipo = 'producto' AND producto_id IS NOT NULL AND segundo_producto_id IS NULL)"
            " OR (tipo = 'miti_miti' AND producto_id IS NOT NULL"
            " AND segundo_producto_id IS NOT NULL)"
            " OR (tipo = 'libre' AND producto_id IS NULL AND segundo_producto_id IS NULL)",
            name="productos_segun_tipo",
        ),
        # La forma es solo de pizzas: un ítem libre nunca la tiene. (Que toda pizza la
        # tenga lo controla el servicio: las ventas de antes de que existiera no la tienen.)
        CheckConstraint("tipo <> 'libre' OR forma IS NULL", name="forma_solo_de_pizzas"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    venta_id: Mapped[int] = mapped_column(ForeignKey("ventas.id"), index=True)

    tipo: Mapped[TipoDeItem] = mapped_column(enum_como_texto(TipoDeItem, "tipo_de_item"))

    # El producto (o la primera mitad, en un miti miti). Vacío en un ítem libre.
    producto_id: Mapped[int | None] = mapped_column(ForeignKey("productos.id"))
    # La segunda mitad: solo en un miti miti.
    segundo_producto_id: Mapped[int | None] = mapped_column(ForeignKey("productos.id"))

    # Copia del nombre y del precio al momento de la venta: si después cambian en el
    # catálogo, esta venta sigue mostrando lo que se cobró.
    nombre: Mapped[str] = mapped_column(String(200))
    # A la piedra o al molde: solo en las pizzas (y el miti miti, que es una pizza).
    forma: Mapped[FormaDePizza | None] = mapped_column(
        enum_como_texto(FormaDePizza, "forma_de_pizza")
    )
    cantidad: Mapped[int]
    precio_unitario: Mapped[int]
    subtotal: Mapped[int]

    venta: Mapped[Venta] = relationship(back_populates="items")

    def __repr__(self) -> str:
        return f"<ItemDeVenta {self.cantidad} x {self.nombre}>"
