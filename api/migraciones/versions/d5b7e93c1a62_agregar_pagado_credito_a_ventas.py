"""agregar pagado_credito a ventas

Revisión: d5b7e93c1a62
Viene después de: 8a41d2c6e5f9
Fecha: 2026-12-26 19:00:00
"""

import sqlalchemy as sa
from alembic import op

# Identificadores que usa Alembic para ordenar las migraciones.
revision = "d5b7e93c1a62"
down_revision = "8a41d2c6e5f9"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Aplica el cambio. Las ventas que ya estaban quedan con 0 pagado con crédito."""
    with op.batch_alter_table("ventas", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("pagado_credito", sa.Integer(), server_default="0", nullable=False)
        )
        batch_op.create_check_constraint(
            op.f("ck_ventas_pagado_credito_no_negativo"), "pagado_credito >= 0"
        )
        # Los pagos ahora suman tres partes.
        batch_op.drop_constraint(op.f("ck_ventas_pagos_cuadran"), type_="check")
        batch_op.create_check_constraint(
            op.f("ck_ventas_pagos_cuadran"),
            "pagado_efectivo + pagado_transferencia + pagado_credito = total",
        )
        batch_op.create_check_constraint(
            op.f("ck_ventas_credito_con_precios_de_credito"),
            "pagado_credito = 0 OR medio_de_precios = 'credito'",
        )


def downgrade() -> None:
    """Deshace el cambio. Falla si ya hay ventas pagadas con crédito."""
    with op.batch_alter_table("ventas", schema=None) as batch_op:
        batch_op.drop_constraint(op.f("ck_ventas_credito_con_precios_de_credito"), type_="check")
        batch_op.drop_constraint(op.f("ck_ventas_pagos_cuadran"), type_="check")
        batch_op.create_check_constraint(
            op.f("ck_ventas_pagos_cuadran"), "pagado_efectivo + pagado_transferencia = total"
        )
        batch_op.drop_constraint(op.f("ck_ventas_pagado_credito_no_negativo"), type_="check")
        batch_op.drop_column("pagado_credito")
