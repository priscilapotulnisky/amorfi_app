"""crear tablas de pedidos (por cobrar) y sus movimientos de stock

Revisión: ed49d12bebdd
Viene después de: d5b7e93c1a62
Fecha: 2026-12-26 14:50:57.617743
"""

import sqlalchemy as sa
from alembic import op
from alembic.operations import BatchOperations

# Identificadores que usa Alembic para ordenar las migraciones.
revision = "ed49d12bebdd"
down_revision = "d5b7e93c1a62"
branch_labels = None
depends_on = None

# Los controles de movimientos_de_stock antes y después de sumar "pedido" y "liberacion".
TIPOS_ANTES = "tipo IN ('produccion', 'venta', 'anulacion')"
TIPOS_DESPUES = "tipo IN ('produccion', 'venta', 'anulacion', 'pedido', 'liberacion')"
SIGNO_ANTES = "(tipo = 'venta') = (cantidad < 0)"
SIGNO_DESPUES = "(tipo IN ('venta', 'pedido')) = (cantidad < 0)"
VENTA_ANTES = "(tipo = 'produccion') = (venta_id IS NULL)"
VENTA_DESPUES = "(tipo IN ('venta', 'anulacion')) = (venta_id IS NOT NULL)"
PEDIDO = "(tipo IN ('pedido', 'liberacion')) = (pedido_id IS NOT NULL)"


def cambiar_control(batch_op: BatchOperations, nombre: str, condicion: str) -> None:
    """Reemplaza un control (CHECK) por otro con el mismo nombre."""
    batch_op.drop_constraint(op.f(nombre), type_="check")
    batch_op.create_check_constraint(op.f(nombre), condicion)


def upgrade() -> None:
    """Aplica el cambio."""
    op.create_table(
        "pedidos",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column(
            "creado_en", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
        ),
        sa.Column("usuario_id", sa.Integer(), nullable=False),
        sa.Column("cliente", sa.String(length=100), nullable=True),
        sa.Column("nota", sa.String(length=300), nullable=True),
        sa.Column("cobrado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("venta_id", sa.Integer(), nullable=True),
        sa.Column("cancelado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancelado_por_id", sa.Integer(), nullable=True),
        sa.CheckConstraint(
            "(cancelado_en IS NULL) = (cancelado_por_id IS NULL)",
            name=op.f("ck_pedidos_cancelacion_completa"),
        ),
        sa.CheckConstraint(
            "(cobrado_en IS NULL) = (venta_id IS NULL)", name=op.f("ck_pedidos_cobro_completo")
        ),
        sa.CheckConstraint(
            "cobrado_en IS NULL OR cancelado_en IS NULL",
            name=op.f("ck_pedidos_cobrado_o_cancelado"),
        ),
        sa.ForeignKeyConstraint(
            ["cancelado_por_id"], ["usuarios.id"], name=op.f("fk_pedidos_cancelado_por_id_usuarios")
        ),
        sa.ForeignKeyConstraint(
            ["usuario_id"], ["usuarios.id"], name=op.f("fk_pedidos_usuario_id_usuarios")
        ),
        sa.ForeignKeyConstraint(
            ["venta_id"], ["ventas.id"], name=op.f("fk_pedidos_venta_id_ventas")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_pedidos")),
        sa.UniqueConstraint("venta_id", name=op.f("uq_pedidos_venta_id")),
    )
    with op.batch_alter_table("pedidos", schema=None) as batch_op:
        batch_op.create_index(batch_op.f("ix_pedidos_creado_en"), ["creado_en"], unique=False)

    op.create_table(
        "items_de_pedido",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("pedido_id", sa.Integer(), nullable=False),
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
        sa.Column("nombre", sa.String(length=100), nullable=True),
        sa.Column("precio", sa.Integer(), nullable=True),
        sa.Column(
            "forma",
            sa.Enum(
                "piedra", "molde", name="forma_de_pizza", native_enum=False, create_constraint=True
            ),
            nullable=True,
        ),
        sa.Column("cantidad", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "(tipo = 'libre' AND nombre IS NOT NULL AND precio IS NOT NULL)"
            " OR (tipo <> 'libre' AND nombre IS NULL AND precio IS NULL)",
            name=op.f("ck_items_de_pedido_nombre_y_precio_solo_del_libre"),
        ),
        sa.CheckConstraint(
            "(tipo = 'producto' AND producto_id IS NOT NULL AND segundo_producto_id IS NULL)"
            " OR (tipo = 'miti_miti' AND producto_id IS NOT NULL"
            " AND segundo_producto_id IS NOT NULL)"
            " OR (tipo = 'libre' AND producto_id IS NULL AND segundo_producto_id IS NULL)",
            name=op.f("ck_items_de_pedido_productos_segun_tipo"),
        ),
        sa.CheckConstraint(
            "tipo <> 'libre' OR forma IS NULL", name=op.f("ck_items_de_pedido_forma_solo_de_pizzas")
        ),
        sa.CheckConstraint("cantidad > 0", name=op.f("ck_items_de_pedido_cantidad_positiva")),
        sa.CheckConstraint(
            "precio IS NULL OR precio > 0", name=op.f("ck_items_de_pedido_precio_positivo")
        ),
        sa.ForeignKeyConstraint(
            ["pedido_id"], ["pedidos.id"], name=op.f("fk_items_de_pedido_pedido_id_pedidos")
        ),
        sa.ForeignKeyConstraint(
            ["producto_id"],
            ["productos.id"],
            name=op.f("fk_items_de_pedido_producto_id_productos"),
        ),
        sa.ForeignKeyConstraint(
            ["segundo_producto_id"],
            ["productos.id"],
            name=op.f("fk_items_de_pedido_segundo_producto_id_productos"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_items_de_pedido")),
    )
    with op.batch_alter_table("items_de_pedido", schema=None) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_items_de_pedido_pedido_id"), ["pedido_id"], unique=False
        )

    # Los movimientos de stock: de qué pedido son, y los dos tipos nuevos. ("liberacion"
    # tiene 10 letras: entra en la columna, que es VARCHAR(10).)
    with op.batch_alter_table("movimientos_de_stock", schema=None) as batch_op:
        batch_op.add_column(sa.Column("pedido_id", sa.Integer(), nullable=True))
        batch_op.create_index(
            batch_op.f("ix_movimientos_de_stock_pedido_id"), ["pedido_id"], unique=False
        )
        batch_op.create_foreign_key(
            batch_op.f("fk_movimientos_de_stock_pedido_id_pedidos"),
            "pedidos",
            ["pedido_id"],
            ["id"],
        )
        cambiar_control(batch_op, "ck_movimientos_de_stock_tipo_de_movimiento", TIPOS_DESPUES)
        cambiar_control(batch_op, "ck_movimientos_de_stock_signo_segun_tipo", SIGNO_DESPUES)
        cambiar_control(batch_op, "ck_movimientos_de_stock_venta_segun_tipo", VENTA_DESPUES)
        batch_op.create_check_constraint(op.f("ck_movimientos_de_stock_pedido_segun_tipo"), PEDIDO)


def downgrade() -> None:
    """Deshace el cambio. Falla si ya hay movimientos de pedidos (habría que borrarlos antes)."""
    with op.batch_alter_table("movimientos_de_stock", schema=None) as batch_op:
        batch_op.drop_constraint(op.f("ck_movimientos_de_stock_pedido_segun_tipo"), type_="check")
        cambiar_control(batch_op, "ck_movimientos_de_stock_venta_segun_tipo", VENTA_ANTES)
        cambiar_control(batch_op, "ck_movimientos_de_stock_signo_segun_tipo", SIGNO_ANTES)
        cambiar_control(batch_op, "ck_movimientos_de_stock_tipo_de_movimiento", TIPOS_ANTES)
        batch_op.drop_constraint(
            batch_op.f("fk_movimientos_de_stock_pedido_id_pedidos"), type_="foreignkey"
        )
        batch_op.drop_index(batch_op.f("ix_movimientos_de_stock_pedido_id"))
        batch_op.drop_column("pedido_id")

    with op.batch_alter_table("items_de_pedido", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_items_de_pedido_pedido_id"))
    op.drop_table("items_de_pedido")

    with op.batch_alter_table("pedidos", schema=None) as batch_op:
        batch_op.drop_index(batch_op.f("ix_pedidos_creado_en"))
    op.drop_table("pedidos")
