"""crear tabla de ingresos

Revisión: 54e565ce429d
Viene después de: ed49d12bebdd
Fecha: 2026-12-27 22:18:40.730307
"""

import sqlalchemy as sa
from alembic import op

# Identificadores que usa Alembic para ordenar las migraciones.
revision = "54e565ce429d"
down_revision = "ed49d12bebdd"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Crea la tabla de ingresos de la caja (plata que entra sin ser una venta)."""
    op.create_table(
        "ingresos",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("caja_id", sa.Integer(), nullable=False),
        sa.Column(
            "creado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.Column("descripcion", sa.String(length=200), nullable=False),
        sa.Column("monto", sa.Integer(), nullable=False),
        sa.Column(
            "medio",
            sa.Enum(
                "efectivo",
                "transferencia",
                name="medio_de_pago",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("anulado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("anulado_por_id", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "(anulado_en IS NULL) = (anulado_por_id IS NULL)",
            name=op.f("ck_ingresos_anulacion_completa"),
        ),
        sa.CheckConstraint("monto > 0", name=op.f("ck_ingresos_monto_positivo")),
        sa.ForeignKeyConstraint(
            ["anulado_por_id"], ["usuarios.id"], name=op.f("fk_ingresos_anulado_por_id_usuarios")
        ),
        sa.ForeignKeyConstraint(["caja_id"], ["cajas.id"], name=op.f("fk_ingresos_caja_id_cajas")),
        sa.ForeignKeyConstraint(
            ["usuario_id"], ["usuarios.id"], name=op.f("fk_ingresos_usuario_id_usuarios")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ingresos")),
    )
    with op.batch_alter_table("ingresos", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_ingresos_caja_id"), ["caja_id"], unique=False)


def downgrade() -> None:
    """Deshace el cambio."""
    with op.batch_alter_table("ingresos", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_ingresos_caja_id"))

    op.drop_table("ingresos")
