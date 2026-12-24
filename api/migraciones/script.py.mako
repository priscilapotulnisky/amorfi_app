"""${message}

Revisión: ${up_revision}
Viene después de: ${down_revision | comma,n}
Fecha: ${create_date}
"""

import sqlalchemy as sa
from alembic import op
${imports if imports else ""}

# Identificadores que usa Alembic para ordenar las migraciones.
revision = ${repr(up_revision)}
down_revision = ${repr(down_revision)}
branch_labels = ${repr(branch_labels)}
depends_on = ${repr(depends_on)}


def upgrade() -> None:
    """Aplica el cambio."""
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    """Deshace el cambio."""
    ${downgrades if downgrades else "pass"}
