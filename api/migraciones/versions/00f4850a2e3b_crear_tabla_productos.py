"""crear tabla productos

Revisión: 00f4850a2e3b
Viene después de: f7b13b6d703c
Fecha: 2026-12-25 19:59:01.986556
"""

import sqlalchemy as sa
from alembic import op

# Identificadores que usa Alembic para ordenar las migraciones.
revision = "00f4850a2e3b"
down_revision = "f7b13b6d703c"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Aplica el cambio."""
    op.create_table(
        "productos",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nombre", sa.String(length=100), nullable=False),
        sa.Column("descripcion", sa.String(length=300), nullable=True),
        sa.Column(
            "categoria",
            sa.Enum(
                "pizza",
                "empanada_comun",
                "empanada_especial",
                "fatay",
                "postre",
                "otro",
                name="categoria",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("precio_efectivo", sa.Integer(), nullable=False),
        sa.Column("precio_transferencia", sa.Integer(), nullable=False),
        sa.Column("activo", sa.Boolean(), server_default="true", nullable=False),
        sa.Column(
            "creado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.CheckConstraint(
            "precio_efectivo > 0", name=op.f("ck_productos_precio_efectivo_positivo")
        ),
        sa.CheckConstraint(
            "precio_transferencia > 0", name=op.f("ck_productos_precio_transferencia_positivo")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_productos")),
        sa.UniqueConstraint("categoria", "nombre", name="uq_productos_categoria_nombre"),
    )


def downgrade() -> None:
    """Deshace el cambio."""
    op.drop_table("productos")
