
from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(Text, nullable=False)
    email: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    rol: Mapped[str] = mapped_column(Text, nullable=False)
    contrasena_hash: Mapped[str | None] = mapped_column(Text)


class Evento(Base):
    __tablename__ = "eventos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(Text, nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text)
    fecha: Mapped[str] = mapped_column(Text, nullable=False)
    lugar: Mapped[str] = mapped_column(Text, nullable=False)
    organizador_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id"), nullable=False
    )
    estado: Mapped[str] = mapped_column(
        Text, nullable=False, default="borrador",
        server_default="borrador"
    )


class Asiento(Base):
    __tablename__ = "asientos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    evento_id: Mapped[int] = mapped_column(
        ForeignKey("eventos.id"), nullable=False
    )
    nombre: Mapped[str] = mapped_column(Text, nullable=False)
    estado: Mapped[str] = mapped_column(
        Text, nullable=False, default="disponible",
        server_default="disponible"
    )

    __table_args__ = (
        UniqueConstraint("evento_id", "nombre"),
        CheckConstraint("estado IN ('disponible', 'vendido')"),
    )


class Zona(Base):
    __tablename__ = "zonas"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    evento_id: Mapped[int] = mapped_column(
        ForeignKey("eventos.id"), nullable=False
    )
    nombre: Mapped[str] = mapped_column(Text, nullable=False)
    disponibilidad_total: Mapped[int] = mapped_column(
        Integer, nullable=False
    )
    disponible: Mapped[int] = mapped_column(Integer, nullable=False)

    __table_args__ = (
        UniqueConstraint("evento_id", "nombre"),
        CheckConstraint("disponibilidad_total >= 0"),
        CheckConstraint("disponible >= 0"),
        CheckConstraint("disponible <= disponibilidad_total"),
    )


class Compra(Base):
    __tablename__ = "compras"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    evento_id: Mapped[int] = mapped_column(
        ForeignKey("eventos.id"), nullable=False
    )
    cliente_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id"), nullable=False
    )
    tipo: Mapped[str] = mapped_column(Text, nullable=False)
    asiento_id: Mapped[int | None] = mapped_column(
        ForeignKey("asientos.id")
    )
    zona_id: Mapped[int | None] = mapped_column(
        ForeignKey("zonas.id")
    )
    operation_id: Mapped[str] = mapped_column(Text, nullable=False)

    __table_args__ = (
        UniqueConstraint("cliente_id", "operation_id"),
        UniqueConstraint("asiento_id"),
        CheckConstraint("tipo IN ('numerada', 'no_numerada')"),
        CheckConstraint(
            "(tipo = 'numerada' AND asiento_id IS NOT NULL "
            "AND zona_id IS NULL) OR "
            "(tipo = 'no_numerada' AND zona_id IS NOT NULL "
            "AND asiento_id IS NULL)"
        ),
    )
