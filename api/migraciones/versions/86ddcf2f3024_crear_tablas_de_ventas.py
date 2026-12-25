"""crear tablas de ventas

Revisión: 86ddcf2f3024
Viene después de: 00f4850a2e3b
Fecha: 2026-12-25 20:29:12.821265
"""

import sqlalchemy as sa
from alembic import op

# Identificadores que usa Alembic para ordenar las migraciones.
revision = "86ddcf2f3024"
down_revision = "00f4850a2e3b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Aplica el cambio."""
    op.create_table(
        "ventas",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column(
            "creada_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.Column(
            "medio_de_precios",
            sa.Enum(
                "efectivo",
                "transferencia",
                name="medio_de_pago",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("subtotal", sa.Integer(), nullable=False),
        sa.Column("descuento_promos", sa.Integer(), server_default="0", nullable=False),
        sa.Column("descuento", sa.Integer(), server_default="0", nullable=False),
        sa.Column("total", sa.Integer(), nullable=False),
        sa.Column("pagado_efectivo", sa.Integer(), nullable=False),
        sa.Column("pagado_transferencia", sa.Integer(), nullable=False),
        sa.Column("cliente", sa.String(length=100), nullable=True),
        sa.Column("nota", sa.String(length=300), nullable=True),
        sa.Column("anulada_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("anulada_por_id", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "(anulada_en IS NULL) = (anulada_por_id IS NULL)",
            name=op.f("ck_ventas_anulacion_completa"),
        ),
        sa.CheckConstraint("descuento >= 0", name=op.f("ck_ventas_descuento_no_negativo")),
        sa.CheckConstraint(
            "descuento_promos >= 0", name=op.f("ck_ventas_descuento_promos_no_negativo")
        ),
        sa.CheckConstraint(
            "pagado_efectivo + pagado_transferencia = total", name=op.f("ck_ventas_pagos_cuadran")
        ),
        sa.CheckConstraint(
            "pagado_efectivo >= 0", name=op.f("ck_ventas_pagado_efectivo_no_negativo")
        ),
        sa.CheckConstraint(
            "pagado_transferencia >= 0", name=op.f("ck_ventas_pagado_transferencia_no_negativo")
        ),
        sa.CheckConstraint("subtotal >= 0", name=op.f("ck_ventas_subtotal_no_negativo")),
        sa.CheckConstraint(
            "total = subtotal - descuento_promos - descuento", name=op.f("ck_ventas_total_cuadra")
        ),
        sa.CheckConstraint("total >= 0", name=op.f("ck_ventas_total_no_negativo")),
        sa.ForeignKeyConstraint(
            ["anulada_por_id"], ["usuarios.id"], name=op.f("fk_ventas_anulada_por_id_usuarios")
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"], ["usuarios.id"], name=op.f("fk_ventas_usuario_id_usuarios")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_ventas")),
    )
    with op.batch_alter_table("ventas", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_ventas_creada_en"), ["creada_en"], unique=False)

    op.create_table(
        "items_de_venta",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("venta_id", sa.Integer(), nullable=False),
        sa.Column(
            "tipo",
            sa.Enum(
                "producto",
                "miti_miti",
                "libre",
                name="tipo_de_item",
                native_enum=False,
                create_constraint=True,
            ),
            nullable=False,
        ),
        sa.Column("producto_id", sa.Integer(), nullable=True),
        sa.Column("segundo_producto_id", sa.Integer(), nullable=True),
        sa.Column("nombre", sa.String(length=200), nullable=False),
        sa.Column("cantidad", sa.Integer(), nullable=False),
        sa.Column("precio_unitario", sa.Integer(), nullable=False),
        sa.Column("subtotal", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "(tipo = 'producto' AND producto_id IS NOT NULL AND segundo_producto_id IS NULL)"
            " OR (tipo = 'miti_miti' AND producto_id IS NOT NULL"
            " AND segundo_producto_id IS NOT NULL)"
            " OR (tipo = 'libre' AND producto_id IS NULL AND segundo_producto_id IS NULL)",
            name=op.f("ck_items_de_venta_productos_segun_tipo"),
        ),
        sa.CheckConstraint("cantidad > 0", name=op.f("ck_items_de_venta_cantidad_positiva")),
        sa.CheckConstraint(
            "precio_unitario >= 0", name=op.f("ck_items_de_venta_precio_unitario_no_negativo")
        ),
        sa.CheckConstraint(
            "subtotal = precio_unitario * cantidad", name=op.f("ck_items_de_venta_subtotal_cuadra")
        ),
        sa.ForeignKeyConstraint(
            ["producto_id"], ["productos.id"], name=op.f("fk_items_de_venta_producto_id_productos")
        ),
        sa.ForeignKeyConstraint(
            ["segundo_producto_id"],
            ["productos.id"],
            name=op.f("fk_items_de_venta_segundo_producto_id_productos"),
        ),
        sa.ForeignKeyConstraint(
            ["venta_id"], ["ventas.id"], name=op.f("fk_items_de_venta_venta_id_ventas")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_items_de_venta")),
    )
    with op.batch_alter_table("items_de_venta", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_items_de_venta_venta_id"), ["venta_id"], unique=False)


def downgrade() -> None:
    """Deshace el cambio."""
    with op.batch_alter_table("items_de_venta", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_items_de_venta_venta_id"))

    op.drop_table("items_de_venta")
    with op.batch_alter_table("ventas", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_ventas_creada_en"))

    op.drop_table("ventas")
