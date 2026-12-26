"""Las tablas de los pedidos por cobrar: lo que se anotó (ej.: por WhatsApp) y se cobra después.

Un pedido no tiene precios: se calculan recién al cobrarlo, con el medio con que se paga.
Al cobrarlo se convierte en una venta. Nunca se borra: si no lo vienen a buscar, se cancela.
Su stock se reserva al guardarlo (movimientos "pedido") y se libera al editarlo, cancelarlo
o cobrarlo (movimientos "liberacion"; al cobrar, la venta lo descuenta como siempre).
"""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from amorfi.extensiones import Base
from amorfi.modelos.venta import FormaDePizza, TipoDeItem, enum_como_texto


class Pedido(Base):
    """Un pedido anotado y todavía sin cobrar (o ya cobrado o cancelado)."""

    __tablename__ = "pedidos"
    __table_args__ = (
        # El cobro y la cancelación van completos (cuándo y qué venta, o cuándo y quién).
        CheckConstraint("(cobrado_en IS NULL) = (venta_id IS NULL)", name="cobro_completo"),
        CheckConstraint(
            "(cancelado_en IS NULL) = (cancelado_por_id IS NULL)", name="cancelacion_completa"
        ),
        # O se cobra, o se cancela: nunca las dos cosas.
        CheckConstraint("cobrado_en IS NULL OR cancelado_en IS NULL", name="cobrado_o_cancelado"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    # Quién lo anotó.
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))

    cliente: Mapped[str | None] = mapped_column(String(100))
    nota: Mapped[str | None] = mapped_column(String(300))

    # Al cobrarlo: cuándo y la venta que generó (una venta sale de un solo pedido).
    cobrado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    venta_id: Mapped[int | None] = mapped_column(ForeignKey("ventas.id"), unique=True)

    # Si no lo vinieron a buscar: cuándo y quién lo canceló.
    cancelado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancelado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))

    # Los ítems, en el orden en que se cargaron. Al editar el pedido se reemplazan.
    items: Mapped[list["ItemDePedido"]] = relationship(
        back_populates="pedido", cascade="all, delete-orphan", order_by="ItemDePedido.id"
    )

    @property
    def pendiente(self) -> bool:
        return self.cobrado_en is None and self.cancelado_en is None

    def __repr__(self) -> str:
        return f"<Pedido {self.id} de {self.cliente or 'sin nombre'}>"


class ItemDePedido(Base):
    """Un renglón de un pedido: como el de una venta, pero sin precio (salvo el ítem libre,
    que lo tiene escrito a mano)."""

    __tablename__ = "items_de_pedido"
    __table_args__ = (
        CheckConstraint("cantidad > 0", name="cantidad_positiva"),
        # Cada tipo de ítem tiene los productos que le corresponden (como en la venta).
        CheckConstraint(
            "(tipo = 'producto' AND producto_id IS NOT NULL AND segundo_producto_id IS NULL)"
            " OR (tipo = 'miti_miti' AND producto_id IS NOT NULL"
            " AND segundo_producto_id IS NOT NULL)"
            " OR (tipo = 'libre' AND producto_id IS NULL AND segundo_producto_id IS NULL)",
            name="productos_segun_tipo",
        ),
        # El nombre y el precio son solo del ítem libre (y ahí son obligatorios).
        CheckConstraint(
            "(tipo = 'libre' AND nombre IS NOT NULL AND precio IS NOT NULL)"
            " OR (tipo <> 'libre' AND nombre IS NULL AND precio IS NULL)",
            name="nombre_y_precio_solo_del_libre",
        ),
        CheckConstraint("precio IS NULL OR precio > 0", name="precio_positivo"),
        CheckConstraint("tipo <> 'libre' OR forma IS NULL", name="forma_solo_de_pizzas"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    pedido_id: Mapped[int] = mapped_column(ForeignKey("pedidos.id"), index=True)

    tipo: Mapped[TipoDeItem] = mapped_column(enum_como_texto(TipoDeItem, "tipo_de_item"))
    producto_id: Mapped[int | None] = mapped_column(ForeignKey("productos.id"))
    segundo_producto_id: Mapped[int | None] = mapped_column(ForeignKey("productos.id"))
    # Solo en el ítem libre.
    nombre: Mapped[str | None] = mapped_column(String(100))
    precio: Mapped[int | None]
    # A la piedra o al molde: en las pizzas y el miti miti.
    forma: Mapped[FormaDePizza | None] = mapped_column(
        enum_como_texto(FormaDePizza, "forma_de_pizza")
    )
    cantidad: Mapped[int]

    pedido: Mapped[Pedido] = relationship(back_populates="items")

    def __repr__(self) -> str:
        return f"<ItemDePedido {self.cantidad} x {self.tipo}>"
