"""crear tabla de salidas de stock

Revisión: f145839c888a
Viene después de: 54e565ce429d
Fecha: 2026-12-28 00:20:56.146760
"""

import sqlalchemy as sa
from alembic import op
from alembic.operations import BatchOperations

# Identificadores que usa Alembic para ordenar las migraciones.
revision = "f145839c888a"
down_revision = "54e565ce429d"
branch_labels = None
depends_on = None

# Los controles de movimientos_de_stock antes y después de sumar "salida" y "devolucion"
# (las dos entran en la columna tipo, que es VARCHAR(10)).
TIPOS_ANTES = "tipo IN ('produccion', 'venta', 'anulacion', 'pedido', 'liberacion')"
TIPOS_DESPUES = (
    "tipo IN ('produccion', 'venta', 'anulacion', 'pedido', 'liberacion', 'salida', 'devolucion')"
)
SIGNO_ANTES = "(tipo IN ('venta', 'pedido')) = (cantidad < 0)"
SIGNO_DESPUES = "(tipo IN ('venta', 'pedido', 'salida')) = (cantidad < 0)"
SALIDA = "(tipo IN ('salida', 'devolucion')) = (salida_id IS NOT NULL)"


def cambiar_control(batch_op: BatchOperations, nombre: str, condicion: str) -> None:
    """Reemplaza un control (CHECK) por otro con el mismo nombre."""
    batch_op.drop_constraint(op.f(nombre), type_="check")
    batch_op.create_check_constraint(op.f(nombre), condicion)


def upgrade() -> None:
    """Aplica el cambio."""
    op.create_table(
        "salidas_de_stock",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column(
            "creado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.Column(
            "motivo",
            sa.Enum(
                "regalo",
                "consumo_personal",
                name="motivo_de_salida",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("nota", sa.String(length=200), nullable=True),
        sa.Column("anulado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("anulado_por_id", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "(anulado_en IS NULL) = (anulado_por_id IS NULL)",
            name=op.f("ck_salidas_de_stock_anulacion_completa"),
        ),
        sa.ForeignKeyConstraint(
            ["anulado_por_id"],
            ["usuarios.id"],
            name=op.f("fk_salidas_de_stock_anulado_por_id_usuarios"),
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"], ["usuarios.id"], name=op.f("fk_salidas_de_stock_usuario_id_usuarios")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_salidas_de_stock")),
    )
    with op.batch_alter_table("salidas_de_stock", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_salidas_de_stock_creado_en"), ["creado_en"], unique=False
        )

    with op.batch_alter_table("movimientos_de_stock", schema=None) as batch_op:
        batch_op.add_column(sa.Column("salida_id", sa.Integer(), nullable=True))
        batch_op.create_index(
            batch_op.f("ix_movimientos_de_stock_salida_id"), ["salida_id"], unique=False
        )
        batch_op.create_foreign_key(
            batch_op.f("fk_movimientos_de_stock_salida_id_salidas_de_stock"),
            "salidas_de_stock",
            ["salida_id"],
            ["id"],
        )
        cambiar_control(batch_op, "ck_movimientos_de_stock_tipo_de_movimiento", TIPOS_DESPUES)
        cambiar_control(batch_op, "ck_movimientos_de_stock_signo_segun_tipo", SIGNO_DESPUES)
        batch_op.create_check_constraint(op.f("ck_movimientos_de_stock_salida_segun_tipo"), SALIDA)


def downgrade() -> None:
    """Deshace el cambio. Falla si ya hay movimientos de salidas (habría que borrarlos antes)."""
    with op.batch_alter_table("movimientos_de_stock", schema=None) as batch_op:
        batch_op.drop_constraint(op.f("ck_movimientos_de_stock_salida_segun_tipo"), type_="check")
        cambiar_control(batch_op, "ck_movimientos_de_stock_signo_segun_tipo", SIGNO_ANTES)
        cambiar_control(batch_op, "ck_movimientos_de_stock_tipo_de_movimiento", TIPOS_ANTES)
        batch_op.drop_constraint(
            batch_op.f("fk_movimientos_de_stock_salida_id_salidas_de_stock"), type_="foreignkey"
        )
        batch_op.drop_index(batch_op.f("ix_movimientos_de_stock_salida_id"))
        batch_op.drop_column("salida_id")

    with op.batch_alter_table("salidas_de_stock", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_salidas_de_stock_creado_en"))

    op.drop_table("salidas_de_stock")
