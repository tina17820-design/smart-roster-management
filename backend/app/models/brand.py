from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Brand(Base):
    __tablename__ = "brands"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True)
    priority: Mapped[int] = mapped_column(default=1)  # 1-3; higher is protected first
    processes: Mapped[list["Process"]] = relationship(back_populates="brand", cascade="all, delete-orphan")
