"""Las tablas de la caja: cada jornada (de la apertura al cierre), sus gastos y sus ingresos.

Lo que debería haber en cada medio se calcula así:
    inicial + lo cobrado en las ventas vigentes + los ingresos vigentes - los gastos vigentes.
Al cerrar se guarda una foto de esos números: el cierre ya no cambia.
"""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from amorfi.extensiones import Base
from amorfi.modelos.medio_de_pago import MedioDePago
from amorfi.modelos.venta import enum_como_texto


class Caja(Base):
    """Una jornada de caja: se abre con lo que hay y se cierra con lo que debería haber."""

    __tablename__ = "cajas"
    __table_args__ = (
        CheckConstraint("efectivo_inicial >= 0", name="efectivo_inicial_no_negativo"),
        CheckConstraint("transferencia_inicial >= 0", name="transferencia_inicial_no_negativa"),
        # El cierre va completo (cuándo, quién y la foto de los números) o no va.
        CheckConstraint(
            "(cerrada_en IS NULL) = (cerrada_por_id IS NULL)"
            " AND (cerrada_en IS NULL) = (efectivo_esperado IS NULL)"
            " AND (cerrada_en IS NULL) = (transferencia_esperada IS NULL)",
            name="cierre_completo",
        ),
        # Nunca hay dos cajas abiertas a la vez: índice único sobre las abiertas.
        Index(
            "uq_cajas_una_sola_abierta",
            text("(cerrada_en IS NULL)"),
            unique=True,
            postgresql_where=text("cerrada_en IS NULL"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    # La apertura: cuándo, quién y con cuánto se empezó en cada medio.
    abierta_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), index=True
    )
    abierta_por_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    efectivo_inicial: Mapped[int]
    transferencia_inicial: Mapped[int]  # el saldo de Mercado Pago al abrir

    # El cierre: vacío mientras la caja está abierta.
    cerrada_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cerrada_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))
    # La foto de lo que debería haber al cerrar. Puede dar negativo (ej.: un gasto pagado
    # con plata que no salió de la caja), por eso no tiene control de signo.
    efectivo_esperado: Mapped[int | None]
    transferencia_esperada: Mapped[int | None]

    gastos: Mapped[list["Gasto"]] = relationship(order_by="Gasto.id")
    ingresos: Mapped[list["Ingreso"]] = relationship(order_by="Ingreso.id")

    @property
    def abierta(self) -> bool:
        return self.cerrada_en is None

    def __repr__(self) -> str:
        estado = "abierta" if self.abierta else "cerrada"
        return f"<Caja {self.id} {estado}>"


class Gasto(Base):
    """Plata que sale de la caja (ej.: un proveedor). No se borra: se anula."""

    __tablename__ = "gastos"
    __table_args__ = (
        CheckConstraint("monto > 0", name="monto_positivo"),
        CheckConstraint(
            "(anulado_en IS NULL) = (anulado_por_id IS NULL)", name="anulacion_completa"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    caja_id: Mapped[int] = mapped_column(ForeignKey("cajas.id"), index=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))

    descripcion: Mapped[str] = mapped_column(String(200))
    monto: Mapped[int]
    medio: Mapped[MedioDePago] = mapped_column(enum_como_texto(MedioDePago, "medio_de_pago"))

    # Vacíos mientras el gasto esté vigente.
    anulado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    anulado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))

    @property
    def anulado(self) -> bool:
        return self.anulado_en is not None

    def __repr__(self) -> str:
        return f"<Gasto {self.id} ${self.monto} {self.medio}>"


class Ingreso(Base):
    """Plata que entra a la caja sin ser una venta (ej.: alguien trae cambio).

    Es como un gasto pero al revés: suma en lo que debería haber. No se borra: se anula.
    """

    __tablename__ = "ingresos"
    __table_args__ = (
        CheckConstraint("monto > 0", name="monto_positivo"),
        CheckConstraint(
            "(anulado_en IS NULL) = (anulado_por_id IS NULL)", name="anulacion_completa"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    caja_id: Mapped[int] = mapped_column(ForeignKey("cajas.id"), index=True)
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))

    descripcion: Mapped[str] = mapped_column(String(200))
    monto: Mapped[int]
    medio: Mapped[MedioDePago] = mapped_column(enum_como_texto(MedioDePago, "medio_de_pago"))

    # Vacíos mientras el ingreso esté vigente.
    anulado_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    anulado_por_id: Mapped[int | None] = mapped_column(ForeignKey("usuarios.id"))

    @property
    def anulado(self) -> bool:
        return self.anulado_en is not None

    def __repr__(self) -> str:
        return f"<Ingreso {self.id} ${self.monto} {self.medio}>"
