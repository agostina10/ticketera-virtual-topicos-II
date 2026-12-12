"""Add persistent per-event virtual queues.

Revision ID: 0005_ventas_colas_eventos
Revises: 0004_ventas_devoluciones
"""

from alembic import op
import sqlalchemy as sa


revision = "0005_ventas_colas_eventos"
down_revision = "0004_ventas_devoluciones"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "configuraciones_cola_evento",
        sa.Column("evento_id", sa.Integer(), nullable=False),
        sa.Column("habilitada", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("capacidad_simultanea", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("maximo_pendientes", sa.Integer(), nullable=False, server_default="100"),
        sa.Column("duracion_turno_segundos", sa.Integer(), nullable=False, server_default="600"),
        sa.CheckConstraint("capacidad_simultanea > 0", name="ck_cola_capacidad_simultanea_positiva"),
        sa.CheckConstraint("maximo_pendientes > 0", name="ck_cola_maximo_pendientes_positivo"),
        sa.CheckConstraint("duracion_turno_segundos > 0", name="ck_cola_duracion_turno_positiva"),
        sa.PrimaryKeyConstraint("evento_id"),
    )
    op.create_table(
        "solicitudes_cola_evento",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("evento_id", sa.Integer(), nullable=False),
        sa.Column("cliente_id", sa.Integer(), nullable=False),
        sa.Column("operation_id", sa.Text(), nullable=False),
        sa.Column("secuencia", sa.Integer(), nullable=False),
        sa.Column("estado", sa.Text(), nullable=False, server_default="esperando"),
        sa.Column("creada_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("turno_otorgado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("vence_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finalizada_en", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint("estado IN ('esperando', 'habilitado', 'comprando', 'comprado', 'cancelado', 'vencido')", name="ck_solicitudes_cola_estado"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("cliente_id", "operation_id", name="uq_solicitudes_cola_cliente_operation"),
        sa.UniqueConstraint("evento_id", "secuencia", name="uq_solicitudes_cola_evento_secuencia"),
    )
    op.create_index("ix_solicitudes_cola_evento_estado_secuencia", "solicitudes_cola_evento", ["evento_id", "estado", "secuencia"])
    op.create_index("ix_solicitudes_cola_cliente_evento", "solicitudes_cola_evento", ["cliente_id", "evento_id"])


def downgrade() -> None:
    op.drop_index("ix_solicitudes_cola_cliente_evento", table_name="solicitudes_cola_evento")
    op.drop_index("ix_solicitudes_cola_evento_estado_secuencia", table_name="solicitudes_cola_evento")
    op.drop_table("solicitudes_cola_evento")
    op.drop_table("configuraciones_cola_evento")