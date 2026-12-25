"""crear tabla usuarios

Revisión: 52b5bb9cc87c
Viene después de: (es la primera)
Fecha: 2026-12-25 18:34:57.783466
"""

import sqlalchemy as sa
from alembic import op

# Identificadores que usa Alembic para ordenar las migraciones.
revision = "52b5bb9cc87c"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Aplica el cambio."""
    op.create_table(
        "usuarios",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nombre_usuario", sa.String(length=50), nullable=False),
        sa.Column("nombre", sa.String(length=100), nullable=False),
        sa.Column("hash_contrasena", sa.String(length=255), nullable=False),
        sa.Column(
            "rol",
            sa.Enum(
                "administrador", "empleado", name="rol", native_enum=False, create_constraint=True
            ),
            nullable=False,
        ),
        sa.Column("activo", sa.Boolean(), server_default="true", nullable=False),
        sa.Column(
            "creado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.CheckConstraint(
            "nombre_usuario = lower(nombre_usuario)",
            name=op.f("ck_usuarios_nombre_usuario_en_minusculas"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_usuarios")),
        sa.UniqueConstraint("nombre_usuario", name=op.f("uq_usuarios_nombre_usuario")),
    )


def downgrade() -> None:
    """Deshace el cambio."""
    op.drop_table("usuarios")
