"""crear tabla sesiones_cerradas

Revisión: 167031bc935a
Viene después de: 52b5bb9cc87c
Fecha: 2026-12-25 19:14:01.979766
"""

import sqlalchemy as sa
from alembic import op

# Identificadores que usa Alembic para ordenar las migraciones.
revision = "167031bc935a"
down_revision = "52b5bb9cc87c"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Aplica el cambio."""
    op.create_table(
        "sesiones_cerradas",
        sa.Column("id_sesion", sa.String(length=32), nullable=False),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.Column(
            "cerrada_en",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("vencia_en", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["usuario_id"], ["usuarios.id"], name=op.f("fk_sesiones_cerradas_usuario_id_usuarios")
        ),
        sa.PrimaryKeyConstraint("id_sesion", name=op.f("pk_sesiones_cerradas")),
    )


def downgrade() -> None:
    """Deshace el cambio."""
    op.drop_table("sesiones_cerradas")
