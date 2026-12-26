"""crear tablas de caja y gastos

Revisión: b7c4a525a830
Viene después de: 704a65f2cf78
Fecha: 2026-12-25 21:37:40.406198
"""

import sqlalchemy as sa
from alembic import op

# Identificadores que usa Alembic para ordenar las migraciones.
revision = "b7c4a525a830"
down_revision = "704a65f2cf78"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Aplica el cambio."""
    op.create_table(
        "cajas",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column(
            "abierta_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("abierta_por_id", sa.Integer(), nullable=False),
        sa.Column("efectivo_inicial", sa.Integer(), nullable=False),
        sa.Column("transferencia_inicial", sa.Integer(), nullable=False),
        sa.Column("cerrada_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cerrada_por_id", sa.Integer(), nullable=True),
        sa.Column("efectivo_esperado", sa.Integer(), nullable=True),
        sa.Column("transferencia_esperada", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "(cerrada_en IS NULL) = (cerrada_por_id IS NULL)"
            " AND (cerrada_en IS NULL) = (efectivo_esperado IS NULL)"
            " AND (cerrada_en IS NULL) = (transferencia_esperada IS NULL)",
            name=op.f("ck_cajas_cierre_completo"),
        ),
        sa.CheckConstraint(
            "efectivo_inicial >= 0", name=op.f("ck_cajas_efectivo_inicial_no_negativo")
        ),
        sa.CheckConstraint(
            "transferencia_inicial >= 0", name=op.f("ck_cajas_transferencia_inicial_no_negativa")
        ),
        sa.ForeignKeyConstraint(
            ["abierta_por_id"], ["usuarios.id"], name=op.f("fk_cajas_abierta_por_id_usuarios")
        ),
        sa.ForeignKeyConstraint(
            ["cerrada_por_id"], ["usuarios.id"], name=op.f("fk_cajas_cerrada_por_id_usuarios")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_cajas")),
    )
    with op.batch_alter_table("cajas", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_cajas_abierta_en"), ["abierta_en"], unique=False)
        batch_op.create_index(
            "uq_cajas_una_sola_abierta",
            [sa.literal_column("(cerrada_en IS NULL)")],
            unique=True,
            postgresql_where=sa.text("cerrada_en IS NULL"),
        )

    op.create_table(
        "gastos",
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
            name=op.f("ck_gastos_anulacion_completa"),
        ),
        sa.CheckConstraint("monto > 0", name=op.f("ck_gastos_monto_positivo")),
        sa.ForeignKeyConstraint(
            ["anulado_por_id"], ["usuarios.id"], name=op.f("fk_gastos_anulado_por_id_usuarios")
        ),
        sa.ForeignKeyConstraint(["caja_id"], ["cajas.id"], name=op.f("fk_gastos_caja_id_cajas")),
        sa.ForeignKeyConstraint(
            ["usuario_id"], ["usuarios.id"], name=op.f("fk_gastos_usuario_id_usuarios")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_gastos")),
    )
    with op.batch_alter_table("gastos", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_gastos_caja_id"), ["caja_id"], unique=False)

    with op.batch_alter_table("ventas", schema=None) as batch_op:
        batch_op.add_column(sa.Column("caja_id", sa.Integer(), nullable=False))
        batch_op.create_index(batch_op.f("ix_ventas_caja_id"), ["caja_id"], unique=False)
        batch_op.create_foreign_key(
            batch_op.f("fk_ventas_caja_id_cajas"), "cajas", ["caja_id"], ["id"]
        )


def downgrade() -> None:
    """Deshace el cambio."""
    with op.batch_alter_table("ventas", schema=None) as batch_op:
        batch_op.drop_constraint(batch_op.f("fk_ventas_caja_id_cajas"), type_="foreignkey")
        batch_op.drop_index(batch_op.f("ix_ventas_caja_id"))
        batch_op.drop_column("caja_id")

    with op.batch_alter_table("gastos", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_gastos_caja_id"))

    op.drop_table("gastos")
    with op.batch_alter_table("cajas", schema=None) as batch_op:
        batch_op.drop_index(
            "uq_cajas_una_sola_abierta", postgresql_where=sa.text("cerrada_en IS NULL")
        )
        batch_op.drop_index(batch_op.f("ix_cajas_abierta_en"))

    op.drop_table("cajas")
