"""agregar forma (piedra o molde) a items_de_venta

Revisión: 3c9e1f0a7d24
Viene después de: b7c4a525a830
Fecha: 2026-12-26 15:00:00
"""

import sqlalchemy as sa
from alembic import op

# Identificadores que usa Alembic para ordenar las migraciones.
revision = "3c9e1f0a7d24"
down_revision = "b7c4a525a830"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Aplica el cambio. La columna queda vacía en las ventas que ya estaban."""
    with op.batch_alter_table("items_de_venta", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column(
                "forma",
                sa.Enum(
                    "piedra",
                    "molde",
                    name="forma_de_pizza",
                    native_enum=False,
                    create_constraint=False,  # el control va aparte, con su nombre
                ),
                nullable=True,
            )
        )
        batch_op.create_check_constraint(
            op.f("ck_items_de_venta_forma_de_pizza"), "forma IN ('piedra', 'molde')"
        )
        batch_op.create_check_constraint(
            op.f("ck_items_de_venta_forma_solo_de_pizzas"), "tipo <> 'libre' OR forma IS NULL"
        )


def downgrade() -> None:
    """Deshace el cambio."""
    with op.batch_alter_table("items_de_venta", schema=None) as batch_op:
        batch_op.drop_constraint(op.f("ck_items_de_venta_forma_solo_de_pizzas"), type_="check")
        batch_op.drop_constraint(op.f("ck_items_de_venta_forma_de_pizza"), type_="check")
        batch_op.drop_column("forma")
