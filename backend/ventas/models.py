from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Asiento(Base):
    __tablename__ = "asientos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    evento_id: Mapped[int] = mapped_column(Integer, nullable=False)
    nombre: Mapped[str] = mapped_column(Text, nullable=False)
    fila: Mapped[str | None] = mapped_column(Text)
    posicion: Mapped[int | None] = mapped_column(Integer)
    categoria: Mapped[str | None] = mapped_column(Text)
    precio_unitario: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    estado: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="disponible",
        server_default="disponible"
    )

    __table_args__ = (
        UniqueConstraint(
            "evento_id",
            "nombre",
            name="uq_asientos_evento_nombre"
        ),
        CheckConstraint(
            "estado IN ('disponible', 'vendido')",
            name="ck_asientos_estado"
        ),
        CheckConstraint(
            "fila IS NULL OR length(trim(fila)) > 0",
            name="ck_asientos_fila"
        ),
        CheckConstraint(
            "posicion IS NULL OR posicion > 0",
            name="ck_asientos_posicion"
        ),
        CheckConstraint(
            "precio_unitario IS NULL OR precio_unitario > 0",
            name="ck_asientos_precio_positivo"
        ),
        UniqueConstraint(
            "evento_id",
            "fila",
            "posicion",
            name="uq_asientos_evento_fila_posicion"
        ),
    )


class Zona(Base):
    __tablename__ = "zonas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    evento_id: Mapped[int] = mapped_column(Integer, nullable=False)
    nombre: Mapped[str] = mapped_column(Text, nullable=False)
    disponibilidad_total: Mapped[int] = mapped_column(
        Integer,
        nullable=False
    )
    disponible: Mapped[int] = mapped_column(Integer, nullable=False)
    precio_unitario: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))

    __table_args__ = (
        CheckConstraint(
            "precio_unitario IS NULL OR precio_unitario > 0",
            name="ck_zonas_precio_positivo"
        ),
        UniqueConstraint(
            "evento_id",
            "nombre",
            name="uq_zonas_evento_nombre"
        ),
        CheckConstraint(
            "disponibilidad_total >= 0",
            name="ck_zonas_disponibilidad_total_no_negativa"
        ),
        CheckConstraint(
            "disponible >= 0",
            name="ck_zonas_disponible_no_negativa"
        ),
        CheckConstraint(
            "disponible <= disponibilidad_total",
            name="ck_zonas_disponible_no_supera_total"
        ),
    )


class OperacionCompra(Base):
    __tablename__ = "operaciones_compra"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    evento_id: Mapped[int] = mapped_column(Integer, nullable=False)
    cliente_id: Mapped[int] = mapped_column(Integer, nullable=False)
    operation_id: Mapped[str] = mapped_column(Text, nullable=False)
    payload_hash: Mapped[str] = mapped_column(Text, nullable=False)
    total: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    creada_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    __table_args__ = (
        CheckConstraint(
            "total IS NULL OR total >= 0",
            name="ck_operaciones_compra_total_no_negativo"
        ),
        UniqueConstraint(
            "cliente_id",
            "operation_id",
            name="uq_operaciones_compra_cliente_operation"
        ),
    )


class Compra(Base):
    __tablename__ = "compras"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    evento_id: Mapped[int] = mapped_column(Integer, nullable=False)
    cliente_id: Mapped[int] = mapped_column(Integer, nullable=False)
    tipo: Mapped[str] = mapped_column(Text, nullable=False)
    asiento_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "asientos.id",
            name="fk_compras_asiento_id_asientos"
        )
    )
    zona_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "zonas.id",
            name="fk_compras_zona_id_zonas"
        )
    )
    operacion_id: Mapped[int | None] = mapped_column(
        ForeignKey(
            "operaciones_compra.id",
            name="fk_compras_operacion_id_operaciones_compra"
        )
    )
    operation_id: Mapped[str] = mapped_column(Text, nullable=False)
    precio_unitario: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    activa: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )

    __table_args__ = (
        CheckConstraint(
            "precio_unitario IS NULL OR precio_unitario > 0",
            name="ck_compras_precio_positivo"
        ),
        CheckConstraint(
            "tipo IN ('numerada', 'no_numerada')",
            name="ck_compras_tipo"
        ),
        CheckConstraint(
            "(tipo = 'numerada' AND asiento_id IS NOT NULL "
            "AND zona_id IS NULL) OR "
            "(tipo = 'no_numerada' AND zona_id IS NOT NULL "
            "AND asiento_id IS NULL)",
            name="ck_compras_selector_por_tipo"
        ),
        Index(
            "ix_compras_cliente_operation",
            "cliente_id",
            "operation_id",
        ),
        Index(
            "uq_compras_asiento_activo",
            "asiento_id",
            unique=True,
            postgresql_where=(
                activa.is_(True) & asiento_id.is_not(None)
            ),
            sqlite_where=(
                activa.is_(True) & asiento_id.is_not(None)
            ),
        ),
    )


class Devolucion(Base):
    __tablename__ = "devoluciones"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cliente_id: Mapped[int] = mapped_column(Integer, nullable=False)
    operation_id: Mapped[str] = mapped_column(Text, nullable=False)
    estado: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="pendiente",
        server_default="pendiente",
    )
    motivo_solicitud: Mapped[str] = mapped_column(Text, nullable=False)
    solicitada_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    administrador_id: Mapped[int | None] = mapped_column(Integer)
    motivo_decision: Mapped[str | None] = mapped_column(Text)
    decidida_en: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    reintegro_simulado: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))

    __table_args__ = (
        UniqueConstraint(
            "cliente_id",
            "operation_id",
            name="uq_devoluciones_cliente_operation",
        ),
        CheckConstraint(
            "estado IN ('pendiente', 'aprobada', 'rechazada')",
            name="ck_devoluciones_estado",
        ),
        CheckConstraint(
            "length(trim(motivo_solicitud)) > 0",
            name="ck_devoluciones_motivo_solicitud",
        ),
        CheckConstraint(
            "reintegro_simulado IS NULL OR reintegro_simulado >= 0",
            name="ck_devoluciones_reintegro_no_negativo",
        ),
    )


class DevolucionCompra(Base):
    __tablename__ = "devoluciones_compras"

    devolucion_id: Mapped[int] = mapped_column(
        ForeignKey(
            "devoluciones.id",
            name="fk_devoluciones_compras_devolucion_id_devoluciones",
        ),
        primary_key=True,
    )
    compra_id: Mapped[int] = mapped_column(
        ForeignKey(
            "compras.id",
            name="fk_devoluciones_compras_compra_id_compras",
        ),
        primary_key=True,
    )
    estado: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="pendiente",
        server_default="pendiente",
    )

    __table_args__ = (
        CheckConstraint(
            "estado IN ('pendiente', 'aprobada', 'rechazada')",
            name="ck_devoluciones_compras_estado",
        ),
        Index(
            "uq_devoluciones_compras_compra_activa",
            "compra_id",
            unique=True,
            postgresql_where=estado.in_(("pendiente", "aprobada")),
            sqlite_where=estado.in_(("pendiente", "aprobada")),
        ),
    )
