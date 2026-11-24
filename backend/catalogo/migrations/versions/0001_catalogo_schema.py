"""Create the independent Catalogo schema.

Revision ID: 0001_catalogo_schema
Revises:
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0001_catalogo_schema"
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "eventos",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("nombre", sa.Text(), nullable=False),
        sa.Column("descripcion", sa.Text(), nullable=True),
        sa.Column("fecha", sa.Text(), nullable=False),
        sa.Column("lugar", sa.Text(), nullable=False),
        sa.Column("organizador_id", sa.Integer(), nullable=False),
        sa.Column(
            "estado",
            sa.Text(),
            server_default="borrador",
            nullable=False
        ),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("eventos")
