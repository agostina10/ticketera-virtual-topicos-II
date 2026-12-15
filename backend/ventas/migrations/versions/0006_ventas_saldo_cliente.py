"""Incorporar saldo del cliente y cancelaciones de eventos."""

from alembic import op
import sqlalchemy as sa

revision = "0006_ventas_saldo_cliente"
down_revision = "0005_ventas_colas_eventos"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "saldos_clientes",
        sa.Column("cliente_id", sa.Integer(), primary_key=True),
        sa.Column(
            "saldo", sa.Numeric(14, 2),
            nullable=False, server_default="0.00"
        ),
        sa.Column(
            "actualizado_en",
            sa.DateTime(timezone=True),
            nullable=False
        ),
        sa.CheckConstraint(
            "saldo >= 0", name="ck_saldo_no_negativo"
        ),
    )

    op.create_table(
        "movimientos_saldo",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "cliente_id", sa.Integer(),
            sa.ForeignKey("saldos_clientes.cliente_id"),
            nullable=False
        ),
        sa.Column("tipo", sa.Text(), nullable=False),
        sa.Column("importe", sa.Numeric(14, 2), nullable=False),
        sa.Column("concepto", sa.Text(), nullable=False),
        sa.Column("referencia", sa.Text(), nullable=False),
        sa.Column(
            "fecha", sa.DateTime(timezone=True), nullable=False
        ),
        sa.CheckConstraint(
            "tipo IN ('acreditacion', 'consumo')",
            name="ck_movimiento_tipo"
        ),
        sa.CheckConstraint(
            "importe > 0", name="ck_movimiento_importe"
        ),
        sa.UniqueConstraint(
            "cliente_id", "referencia",
            name="uq_movimiento_cliente_referencia"
        ),
    )

    op.create_index(
        "ix_movimientos_saldo_cliente",
        "movimientos_saldo",
        ["cliente_id"]
    )

    op.create_table(
        "cancelaciones_evento",
        sa.Column("evento_id", sa.Integer(), primary_key=True),
        sa.Column("administrador_id", sa.Integer(), nullable=False),
        sa.Column(
            "estado", sa.Text(),
            nullable=False, server_default="pendiente"
        ),
        sa.CheckConstraint(
            "estado IN ('pendiente', 'completada')",
            name="ck_cancelacion_estado"
        ),
        sa.Column(
            "fecha", sa.DateTime(timezone=True), nullable=False
        ),
        sa.Column(
            "total_reintegrado", sa.Numeric(14, 2), nullable=False
        ),
        sa.Column(
            "entradas_reintegradas", sa.Integer(), nullable=False
        ),
        sa.CheckConstraint(
            "total_reintegrado >= 0",
            name="ck_cancelacion_total"
        ),
        sa.CheckConstraint(
            "entradas_reintegradas >= 0",
            name="ck_cancelacion_entradas"
        ),
    )

    op.add_column(
        "operaciones_compra",
        sa.Column(
            "saldo_aplicado", sa.Numeric(14, 2),
            nullable=False, server_default="0.00"
        )
    )


    op.add_column(
        "operaciones_compra",
        sa.Column("medio_pago", sa.Text(), nullable=True)
    )


def downgrade():
    op.drop_column("operaciones_compra", "medio_pago")
    op.drop_column("operaciones_compra", "saldo_aplicado")
    op.drop_table("cancelaciones_evento")
    op.drop_index(
        "ix_movimientos_saldo_cliente",
        table_name="movimientos_saldo"
    )
    op.drop_table("movimientos_saldo")
    op.drop_table("saldos_clientes")
