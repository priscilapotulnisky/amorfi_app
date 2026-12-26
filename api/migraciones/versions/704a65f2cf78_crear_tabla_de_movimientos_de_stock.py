"""crear tabla de movimientos de stock

Revisión: 704a65f2cf78
Viene después de: 917de941b6a8
Fecha: 2026-12-25 21:18:04.855745
"""

import sqlalchemy as sa
from alembic import op

# Identificadores que usa Alembic para ordenar las migraciones.
revision = "704a65f2cf78"
down_revision = "917de941b6a8"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Aplica el cambio."""
    op.create_table(
        "movimientos_de_stock",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column(
            "creado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column("producto_id", sa.Integer(), nullable=False),
        sa.Column(
            "tipo",
            sa.Enum(
                "produccion",
                "venta",
                "anulacion",
                name="tipo_de_movimiento",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("cantidad", sa.Integer(), nullable=False),
        sa.Column("venta_id", sa.Integer(), nullable=True),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "(tipo = 'produccion') = (venta_id IS NULL)",
            name=op.f("ck_movimientos_de_stock_venta_segun_tipo"),
        ),
        sa.CheckConstraint(
            "(tipo = 'venta') = (cantidad < 0)",
            name=op.f("ck_movimientos_de_stock_signo_segun_tipo"),
        ),
        sa.CheckConstraint("cantidad <> 0", name=op.f("ck_movimientos_de_stock_cantidad_no_cero")),
        sa.ForeignKeyConstraint(
            ["producto_id"],
            ["productos.id"],
            name=op.f("fk_movimientos_de_stock_producto_id_productos"),
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"],
            ["usuarios.id"],
            name=op.f("fk_movimientos_de_stock_usuario_id_usuarios"),
        ),
        sa.ForeignKeyConstraint(
            ["venta_id"], ["ventas.id"], name=op.f("fk_movimientos_de_stock_venta_id_ventas")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_movimientos_de_stock")),
    )
    with op.batch_alter_table("movimientos_de_stock", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_movimientos_de_stock_producto_id"), ["producto_id"], unique=False
        )
        batch_op.create_index(
            batch_op.f("ix_movimientos_de_stock_venta_id"), ["venta_id"], unique=False
        )


def downgrade() -> None:
    """Deshace el cambio."""
    with op.batch_alter_table("movimientos_de_stock", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_movimientos_de_stock_venta_id"))
        batch_op.drop_index(batch_op.f("ix_movimientos_de_stock_producto_id"))

    op.drop_table("movimientos_de_stock")
