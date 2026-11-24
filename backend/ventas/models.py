from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Integer,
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

    __table_args__ = (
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
    operation_id: Mapped[str] = mapped_column(Text, nullable=False)

    __table_args__ = (
        UniqueConstraint(
            "cliente_id",
            "operation_id",
            name="uq_compras_cliente_operation"
        ),
        UniqueConstraint(
            "asiento_id",
            name="uq_compras_asiento"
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
    )
