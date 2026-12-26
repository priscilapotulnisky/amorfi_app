"""crear tablas de promos

Revisión: 917de941b6a8
Viene después de: 86ddcf2f3024
Fecha: 2026-12-25 21:00:43.472632
"""

import sqlalchemy as sa
from alembic import op

# Identificadores que usa Alembic para ordenar las migraciones.
revision = "917de941b6a8"
down_revision = "86ddcf2f3024"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Aplica el cambio."""
    op.create_table(
        "promos",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nombre", sa.String(length=100), nullable=False),
        sa.Column("precio_efectivo", sa.Integer(), nullable=False),
        sa.Column("precio_transferencia", sa.Integer(), nullable=True),
        sa.Column("activo", sa.Boolean(), server_default="true", nullable=False),
        sa.Column(
            "creado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.CheckConstraint("precio_efectivo > 0", name=op.f("ck_promos_precio_efectivo_positivo")),
        sa.CheckConstraint(
            "precio_transferencia IS NULL OR precio_transferencia > 0",
            name=op.f("ck_promos_precio_transferencia_positivo"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_promos")),
        sa.UniqueConstraint("nombre", name=op.f("uq_promos_nombre")),
    )
    op.create_table(
        "componentes_de_promo",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("promo_id", sa.Integer(), nullable=False),
        sa.Column("producto_id", sa.Integer(), nullable=True),
        sa.Column(
            "categoria",
            sa.Enum(
                "pizza",
                "empanada_comun",
                "empanada_especial",
                "fatay",
                "postre",
                "otro",
                name="categoria_de_componente",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=True,
        ),
        sa.Column("cantidad", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "(producto_id IS NULL) <> (categoria IS NULL)",
            name=op.f("ck_componentes_de_promo_producto_o_categoria"),
        ),
        sa.CheckConstraint("cantidad > 0", name=op.f("ck_componentes_de_promo_cantidad_positiva")),
        sa.ForeignKeyConstraint(
            ["producto_id"],
            ["productos.id"],
            name=op.f("fk_componentes_de_promo_producto_id_productos"),
        ),
        sa.ForeignKeyConstraint(
            ["promo_id"], ["promos.id"], name=op.f("fk_componentes_de_promo_promo_id_promos")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_componentes_de_promo")),
    )
    with op.batch_alter_table("componentes_de_promo", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_componentes_de_promo_promo_id"), ["promo_id"], unique=False
        )

    op.create_table(
        "promos_aplicadas",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("venta_id", sa.Integer(), nullable=False),
        sa.Column("promo_id", sa.Integer(), nullable=False),
        sa.Column("nombre", sa.String(length=100), nullable=False),
        sa.Column("veces", sa.Integer(), nullable=False),
        sa.Column("ahorro", sa.Integer(), nullable=False),
        sa.CheckConstraint("ahorro > 0", name=op.f("ck_promos_aplicadas_ahorro_positivo")),
        sa.CheckConstraint("veces > 0", name=op.f("ck_promos_aplicadas_veces_positiva")),
        sa.ForeignKeyConstraint(
            ["promo_id"], ["promos.id"], name=op.f("fk_promos_aplicadas_promo_id_promos")
        ),
        sa.ForeignKeyConstraint(
            ["venta_id"], ["ventas.id"], name=op.f("fk_promos_aplicadas_venta_id_ventas")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_promos_aplicadas")),
    )
    with op.batch_alter_table("promos_aplicadas", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_promos_aplicadas_venta_id"), ["venta_id"], unique=False
        )


def downgrade() -> None:
    """Deshace el cambio."""
    with op.batch_alter_table("promos_aplicadas", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_promos_aplicadas_venta_id"))

    op.drop_table("promos_aplicadas")
    with op.batch_alter_table("componentes_de_promo", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_componentes_de_promo_promo_id"))

    op.drop_table("componentes_de_promo")
    op.drop_table("promos")
