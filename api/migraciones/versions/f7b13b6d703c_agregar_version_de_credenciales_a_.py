"""agregar version_de_credenciales a usuarios

Revisión: f7b13b6d703c
Viene después de: 167031bc935a
Fecha: 2026-12-25 19:36:31.479044
"""

import sqlalchemy as sa
from alembic import op

# Identificadores que usa Alembic para ordenar las migraciones.
revision = "f7b13b6d703c"
down_revision = "167031bc935a"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Aplica el cambio."""
    with op.batch_alter_table("usuarios", schema=None) as batch_op:
        batch_op.add_column(
            sa.Column("version_de_credenciales", sa.Integer(), server_default="0", nullable=False)
        )


def downgrade() -> None:
    """Deshace el cambio."""
    with op.batch_alter_table("usuarios", schema=None) as batch_op:
        batch_op.drop_column("version_de_credenciales")
