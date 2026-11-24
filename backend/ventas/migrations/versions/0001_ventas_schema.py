"""Create the independent Ventas schema.

Revision ID: 0001_ventas_schema
Revises:
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0001_ventas_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "asientos",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("evento_id", sa.Integer(), nullable=False),
        sa.Column("nombre", sa.Text(), nullable=False),
        sa.Column(
            "estado",
            sa.Text(),
            server_default="disponible",
            nullable=False
        ),
        sa.CheckConstraint(
            "estado IN ('disponible', 'vendido')",
            name="ck_asientos_estado"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "evento_id",
            "nombre",
            name="uq_asientos_evento_nombre"
        ),
    )
    op.create_table(
        "zonas",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("evento_id", sa.Integer(), nullable=False),
        sa.Column("nombre", sa.Text(), nullable=False),
        sa.Column("disponibilidad_total", sa.Integer(), nullable=False),
        sa.Column("disponible", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "disponibilidad_total >= 0",
            name="ck_zonas_disponibilidad_total_no_negativa"
        ),
        sa.CheckConstraint(
            "disponible >= 0",
            name="ck_zonas_disponible_no_negativa"
        ),
        sa.CheckConstraint(
            "disponible <= disponibilidad_total",
            name="ck_zonas_disponible_no_supera_total"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "evento_id",
            "nombre",
            name="uq_zonas_evento_nombre"
        ),
    )
    op.create_table(
        "compras",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("evento_id", sa.Integer(), nullable=False),
        sa.Column("cliente_id", sa.Integer(), nullable=False),
        sa.Column("tipo", sa.Text(), nullable=False),
        sa.Column("asiento_id", sa.Integer(), nullable=True),
        sa.Column("zona_id", sa.Integer(), nullable=True),
        sa.Column("operation_id", sa.Text(), nullable=False),
        sa.CheckConstraint(
            "tipo IN ('numerada', 'no_numerada')",
            name="ck_compras_tipo"
        ),
        sa.CheckConstraint(
            "(tipo = 'numerada' AND asiento_id IS NOT NULL "
            "AND zona_id IS NULL) OR "
            "(tipo = 'no_numerada' AND zona_id IS NOT NULL "
            "AND asiento_id IS NULL)",
            name="ck_compras_selector_por_tipo"
        ),
        sa.ForeignKeyConstraint(
            ["asiento_id"],
            ["asientos.id"],
            name="fk_compras_asiento_id_asientos"
        ),
        sa.ForeignKeyConstraint(
            ["zona_id"],
            ["zonas.id"],
            name="fk_compras_zona_id_zonas"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "cliente_id",
            "operation_id",
            name="uq_compras_cliente_operation"
        ),
        sa.UniqueConstraint(
            "asiento_id",
            name="uq_compras_asiento"
        ),
    )


def downgrade() -> None:
    op.drop_table("compras")
    op.drop_table("zonas")
    op.drop_table("asientos")
