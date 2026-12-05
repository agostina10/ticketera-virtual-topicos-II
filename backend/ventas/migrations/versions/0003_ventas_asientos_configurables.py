"""Allow configurable seat rows and positions.

Revision ID: 0003_ventas_asientos_config
Revises: 0002_ventas_precios_operaciones
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_ventas_asientos_config"
down_revision = "0002_ventas_precios_operaciones"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.drop_constraint("ck_asientos_fila", "asientos", type_="check")
    op.drop_constraint("ck_asientos_posicion", "asientos", type_="check")
    op.create_check_constraint(
        "ck_asientos_fila", "asientos", "fila IS NULL OR length(trim(fila)) > 0"
    )
    op.create_check_constraint(
        "ck_asientos_posicion", "asientos", "posicion IS NULL OR posicion > 0"
    )


def downgrade() -> None:
    # Do not discard or rewrite seats to fit the previous layout.
    op.execute(sa.text("LOCK TABLE asientos IN ACCESS EXCLUSIVE MODE"))
    op.execute(sa.text("""
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM asientos
                WHERE (fila IS NOT NULL AND fila NOT IN ('A', 'B', 'C'))
                   OR (posicion IS NOT NULL AND posicion NOT BETWEEN 1 AND 8)
            ) THEN
                RAISE EXCEPTION 'No se puede revertir: existen asientos fuera de la distribucion anterior';
            END IF;
        END $$;
    """))
    op.drop_constraint("ck_asientos_fila", "asientos", type_="check")
    op.drop_constraint("ck_asientos_posicion", "asientos", type_="check")
    op.create_check_constraint(
        "ck_asientos_fila", "asientos", "fila IS NULL OR fila IN ('A', 'B', 'C')"
    )
    op.create_check_constraint(
        "ck_asientos_posicion", "asientos", "posicion IS NULL OR posicion BETWEEN 1 AND 8"
    )
