"""agregar crédito al medio de precios de las ventas

Revisión: 8a41d2c6e5f9
Viene después de: 3c9e1f0a7d24
Fecha: 2026-12-26 18:00:00
"""

from alembic import op

# Identificadores que usa Alembic para ordenar las migraciones.
revision = "8a41d2c6e5f9"
down_revision = "3c9e1f0a7d24"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Aplica el cambio: el medio de precios acepta también "credito".

    La columna ya es texto (VARCHAR(13)) y "credito" entra: solo cambia el control de
    valores, que ahora se llama como su lista (medio_de_precios).
    """
    with op.batch_alter_table("ventas", schema=None) as batch_op:
        batch_op.drop_constraint(op.f("ck_ventas_medio_de_pago"), type_="check")
        batch_op.create_check_constraint(
            op.f("ck_ventas_medio_de_precios"),
            "medio_de_precios IN ('efectivo', 'transferencia', 'credito')",
        )


def downgrade() -> None:
    """Deshace el cambio. Falla si ya hay ventas con crédito (habría que pasarlas antes)."""
    with op.batch_alter_table("ventas", schema=None) as batch_op:
        batch_op.drop_constraint(op.f("ck_ventas_medio_de_precios"), type_="check")
        batch_op.create_check_constraint(
            op.f("ck_ventas_medio_de_pago"),
            "medio_de_precios IN ('efectivo', 'transferencia')",
        )
