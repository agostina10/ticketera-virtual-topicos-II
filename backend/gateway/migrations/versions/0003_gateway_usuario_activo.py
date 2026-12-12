"""Add persistent active status to users.

Revision ID: 0003_gateway_usuario_activo
Revises: 0002_gateway_password_reset
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0003_gateway_usuario_activo"
down_revision: Union[str, Sequence[str], None] = "0002_gateway_password_reset"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "usuarios",
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.text("true")),
    )
    op.alter_column("usuarios", "activo", server_default=None)


def downgrade() -> None:
    op.drop_column("usuarios", "activo")