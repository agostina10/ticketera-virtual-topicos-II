"""Add seat pricing and grouped purchase operations.

Revision ID: 0002_ventas_precios_operaciones
Revises: 0001_ventas_schema
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0002_ventas_precios_operaciones"
down_revision: Union[str, Sequence[str], None] = "0001_ventas_schema"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        """
        DO $migration$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM asientos
                GROUP BY evento_id
                HAVING count(*) <> 24
                    OR count(*) FILTER (
                        WHERE nombre !~ '^A([1-9]|1[0-9]|2[0-4])$'
                    ) > 0
            ) THEN
                RAISE EXCEPTION
                    'Migración cancelada: inventario numerado no reconocido';
            END IF;

            IF EXISTS (
                SELECT 1
                FROM compras c
                JOIN asientos a ON a.id = c.asiento_id
                WHERE c.evento_id <> a.evento_id
            ) OR EXISTS (
                SELECT 1
                FROM compras c
                JOIN zonas z ON z.id = c.zona_id
                WHERE c.evento_id <> z.evento_id
            ) THEN
                RAISE EXCEPTION
                    'Migración cancelada: compra e inventario pertenecen a eventos distintos';
            END IF;
        END
        $migration$;
        """
    )

    op.add_column("asientos", sa.Column("fila", sa.Text(), nullable=True))
    op.add_column("asientos", sa.Column("posicion", sa.Integer(), nullable=True))
    op.add_column("asientos", sa.Column("categoria", sa.Text(), nullable=True))
    op.add_column(
        "asientos",
        sa.Column("precio_unitario", sa.Numeric(10, 2), nullable=True),
    )
    op.add_column(
        "zonas",
        sa.Column("precio_unitario", sa.Numeric(10, 2), nullable=True),
    )
    op.add_column(
        "compras",
        sa.Column("precio_unitario", sa.Numeric(10, 2), nullable=True),
    )
    op.add_column(
        "compras",
        sa.Column("operacion_id", sa.Integer(), nullable=True),
    )

    op.execute(
        """
        UPDATE asientos
        SET fila = CASE
                WHEN substring(nombre FROM 2)::integer <= 8 THEN 'A'
                WHEN substring(nombre FROM 2)::integer <= 16 THEN 'B'
                ELSE 'C'
            END,
            posicion = ((substring(nombre FROM 2)::integer - 1) % 8) + 1,
            categoria = CASE
                WHEN substring(nombre FROM 2)::integer <= 8 THEN 'preferencial'
                WHEN substring(nombre FROM 2)::integer <= 16 THEN 'intermedia'
                ELSE 'economica'
            END,
            precio_unitario = CASE
                WHEN substring(nombre FROM 2)::integer <= 8 THEN 500
                WHEN substring(nombre FROM 2)::integer <= 16 THEN 390
                ELSE 150
            END
        """
    )

    op.create_table(
        "operaciones_compra",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("evento_id", sa.Integer(), nullable=False),
        sa.Column("cliente_id", sa.Integer(), nullable=False),
        sa.Column("operation_id", sa.Text(), nullable=False),
        sa.Column("payload_hash", sa.Text(), nullable=False),
        sa.Column("total", sa.Numeric(10, 2), nullable=True),
        sa.Column("creada_en", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "total IS NULL OR total >= 0",
            name="ck_operaciones_compra_total_no_negativo",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "cliente_id",
            "operation_id",
            name="uq_operaciones_compra_cliente_operation",
        ),
    )
    op.execute(
        """
        INSERT INTO operaciones_compra (
            evento_id,
            cliente_id,
            operation_id,
            payload_hash
        )
        SELECT
            evento_id,
            cliente_id,
            operation_id,
            md5(
                evento_id::text || '|' || tipo || '|' ||
                COALESCE(asiento_id::text, '') || '|' ||
                COALESCE(zona_id::text, '')
            )
        FROM compras
        """
    )
    op.execute(
        """
        UPDATE compras c
        SET operacion_id = o.id
        FROM operaciones_compra o
        WHERE c.cliente_id = o.cliente_id
            AND c.operation_id = o.operation_id
        """
    )
    op.execute(
        """
        DO $migration$
        BEGIN
            IF EXISTS (SELECT 1 FROM compras WHERE operacion_id IS NULL) THEN
                RAISE EXCEPTION
                    'Migración cancelada: quedaron compras sin operación';
            END IF;
        END
        $migration$;
        """
    )

    op.drop_constraint(
        "uq_compras_cliente_operation",
        "compras",
        type_="unique",
    )
    op.create_index(
        "ix_compras_cliente_operation",
        "compras",
        ["cliente_id", "operation_id"],
        unique=False,
    )
    op.create_foreign_key(
        "fk_compras_operacion_id_operaciones_compra",
        "compras",
        "operaciones_compra",
        ["operacion_id"],
        ["id"],
    )
    op.create_unique_constraint(
        "uq_asientos_evento_fila_posicion",
        "asientos",
        ["evento_id", "fila", "posicion"],
    )
    op.create_check_constraint(
        "ck_asientos_fila",
        "asientos",
        "fila IS NULL OR fila IN ('A', 'B', 'C')",
    )
    op.create_check_constraint(
        "ck_asientos_posicion",
        "asientos",
        "posicion IS NULL OR posicion BETWEEN 1 AND 8",
    )
    op.create_check_constraint(
        "ck_asientos_precio_positivo",
        "asientos",
        "precio_unitario IS NULL OR precio_unitario > 0",
    )
    op.create_check_constraint(
        "ck_zonas_precio_positivo",
        "zonas",
        "precio_unitario IS NULL OR precio_unitario > 0",
    )
    op.create_check_constraint(
        "ck_compras_precio_positivo",
        "compras",
        "precio_unitario IS NULL OR precio_unitario > 0",
    )


def downgrade() -> None:
    op.execute(
        """
        DO $migration$
        BEGIN
            IF EXISTS (
                SELECT 1
                FROM compras
                GROUP BY cliente_id, operation_id
                HAVING count(*) > 1
            ) THEN
                RAISE EXCEPTION
                    'Rollback cancelado: hay operaciones con varias entradas';
            END IF;
        END
        $migration$;
        """
    )

    op.drop_constraint("ck_compras_precio_positivo", "compras", type_="check")
    op.drop_constraint("ck_zonas_precio_positivo", "zonas", type_="check")
    op.drop_constraint("ck_asientos_precio_positivo", "asientos", type_="check")
    op.drop_constraint("ck_asientos_posicion", "asientos", type_="check")
    op.drop_constraint("ck_asientos_fila", "asientos", type_="check")
    op.drop_constraint(
        "uq_asientos_evento_fila_posicion",
        "asientos",
        type_="unique",
    )
    op.drop_constraint(
        "fk_compras_operacion_id_operaciones_compra",
        "compras",
        type_="foreignkey",
    )
    op.drop_index("ix_compras_cliente_operation", table_name="compras")
    op.create_unique_constraint(
        "uq_compras_cliente_operation",
        "compras",
        ["cliente_id", "operation_id"],
    )
    op.drop_column("compras", "operacion_id")
    op.drop_column("compras", "precio_unitario")
    op.drop_table("operaciones_compra")
    op.drop_column("zonas", "precio_unitario")
    op.drop_column("asientos", "precio_unitario")
    op.drop_column("asientos", "categoria")
    op.drop_column("asientos", "posicion")
    op.drop_column("asientos", "fila")
