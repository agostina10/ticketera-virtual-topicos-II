"""Add metadata fields to catalog events.

Revision ID: 0002_catalogo_metadatos
Revises: 0001_catalogo_schema
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0002_catalogo_metadatos"
down_revision: Union[str, Sequence[str], None] = "0001_catalogo_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("eventos", sa.Column("ciudad", sa.Text(), nullable=False, server_default="CABA"))
    op.add_column("eventos", sa.Column("categoria", sa.Text(), nullable=False, server_default="Música en vivo"))
    op.add_column("eventos", sa.Column("precio", sa.Numeric(10, 2), nullable=False, server_default="150"))
    op.add_column("eventos", sa.Column("imagen", sa.Text(), nullable=True))
    op.add_column("eventos", sa.Column("capacidad", sa.Integer(), nullable=False, server_default="100"))
    op.add_column("eventos", sa.Column("modalidad", sa.Text(), nullable=False, server_default="numerada"))
    op.create_check_constraint("ck_eventos_precio_positivo", "eventos", "precio > 0")
    op.create_check_constraint("ck_eventos_capacidad_positiva", "eventos", "capacidad > 0")


def downgrade() -> None:
    op.drop_constraint("ck_eventos_capacidad_positiva", "eventos", type="check")
    op.drop_constraint("ck_eventos_precio_positivo", "eventos", type="check")
    op.drop_column("eventos", "modalidad")
    op.drop_column("eventos", "capacidad")
    op.drop_column("eventos", "imagen")
    op.drop_column("eventos", "precio")
    op.drop_column("eventos", "categoria")
    op.drop_column("eventos", "ciudad")
