from sqlalchemy import Integer, Numeric, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Evento(Base):
    __tablename__ = "eventos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    nombre: Mapped[str] = mapped_column(Text, nullable=False)
    descripcion: Mapped[str | None] = mapped_column(Text)
    fecha: Mapped[str] = mapped_column(Text, nullable=False)
    lugar: Mapped[str] = mapped_column(Text, nullable=False)
    ciudad: Mapped[str] = mapped_column(Text, nullable=False, default="CABA")
    categoria: Mapped[str] = mapped_column(Text, nullable=False, default="Música en vivo")
    precio: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False, default=150)
    imagen: Mapped[str | None] = mapped_column(Text)
    capacidad: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    modalidad: Mapped[str] = mapped_column(Text, nullable=False, default="numerada")
    organizador_id: Mapped[int] = mapped_column(Integer, nullable=False)
    estado: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="borrador",
        server_default="borrador"
    )
