"""Add auditable returns and active seat assignments.

Revision ID: 0004_ventas_devoluciones
Revises: 0003_ventas_asientos_config
"""

from alembic import op
import sqlalchemy as sa


revision = "0004_ventas_devoluciones"
down_revision = "0003_ventas_asientos_config"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "compras",
        sa.Column(
            "activa",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
    )
    op.drop_constraint("uq_compras_asiento", "compras", type_="unique")
    op.create_index(
        "uq_compras_asiento_activo",
        "compras",
        ["asiento_id"],
        unique=True,
        postgresql_where=sa.text("activa AND asiento_id IS NOT NULL"),
    )

    op.create_table(
        "devoluciones",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("cliente_id", sa.Integer(), nullable=False),
        sa.Column("operation_id", sa.Text(), nullable=False),
        sa.Column(
            "estado",
            sa.Text(),
            nullable=False,
            server_default=sa.text("'pendiente'"),
        ),
        sa.Column("motivo_solicitud", sa.Text(), nullable=False),
        sa.Column("solicitada_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("administrador_id", sa.Integer(), nullable=True),
        sa.Column("motivo_decision", sa.Text(), nullable=True),
        sa.Column("decidida_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("reintegro_simulado", sa.Numeric(10, 2), nullable=True),
        sa.CheckConstraint(
            "estado IN ('pendiente', 'aprobada', 'rechazada')",
            name="ck_devoluciones_estado",
        ),
        sa.CheckConstraint(
            "length(trim(motivo_solicitud)) > 0",
            name="ck_devoluciones_motivo_solicitud",
        ),
        sa.CheckConstraint(
            "reintegro_simulado IS NULL OR reintegro_simulado >= 0",
            name="ck_devoluciones_reintegro_no_negativo",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "cliente_id",
            "operation_id",
            name="uq_devoluciones_cliente_operation",
        ),
    )
    op.create_table(
        "devoluciones_compras",
        sa.Column("devolucion_id", sa.Integer(), nullable=False),
        sa.Column("compra_id", sa.Integer(), nullable=False),
        sa.Column(
            "estado",
            sa.Text(),
            nullable=False,
            server_default=sa.text("'pendiente'"),
        ),
        sa.CheckConstraint(
            "estado IN ('pendiente', 'aprobada', 'rechazada')",
            name="ck_devoluciones_compras_estado",
        ),
        sa.ForeignKeyConstraint(
            ["devolucion_id"],
            ["devoluciones.id"],
            name="fk_devoluciones_compras_devolucion_id_devoluciones",
        ),
        sa.ForeignKeyConstraint(
            ["compra_id"],
            ["compras.id"],
            name="fk_devoluciones_compras_compra_id_compras",
        ),
        sa.PrimaryKeyConstraint("devolucion_id", "compra_id"),
    )
    op.create_index(
        "uq_devoluciones_compras_compra_activa",
        "devoluciones_compras",
        ["compra_id"],
        unique=True,
        postgresql_where=sa.text("estado IN ('pendiente', 'aprobada')"),
    )


def downgrade() -> None:
    op.drop_index(
        "uq_devoluciones_compras_compra_activa",
        table_name="devoluciones_compras",
    )
    op.drop_table("devoluciones_compras")
    op.drop_table("devoluciones")
    op.drop_index("uq_compras_asiento_activo", table_name="compras")
    op.execute(
        """
        DO $migration$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM compras
                WHERE asiento_id IS NOT NULL
                GROUP BY asiento_id
                HAVING count(*) > 1
            ) THEN
                RAISE EXCEPTION
                    'Rollback cancelado: hay ventas históricas múltiples por asiento';
            END IF;
        END
        $migration$;
        """
    )
    op.create_unique_constraint(
        "uq_compras_asiento",
        "compras",
        ["asiento_id"],
    )
    op.drop_column("compras", "activa")