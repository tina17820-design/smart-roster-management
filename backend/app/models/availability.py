import datetime as dt

from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Availability(Base):
    """A date on which an employee cannot work (not a formal leave)."""
    __tablename__ = "availability"
    __table_args__ = (UniqueConstraint("employee_id", "date"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id", ondelete="CASCADE"))
    date: Mapped[dt.date]
    reason: Mapped[str] = mapped_column(default="")


class Leave(Base):
    __tablename__ = "leaves"
    __table_args__ = (
        CheckConstraint("end_date >= start_date"),
        CheckConstraint("kind IN ('LEAVE','COMP_OFF')"),
        CheckConstraint("status IN ('PENDING','APPROVED','REJECTED')"),
    )
    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id", ondelete="CASCADE"))
    start_date: Mapped[dt.date]
    end_date: Mapped[dt.date]
    kind: Mapped[str] = mapped_column(default="LEAVE")
    status: Mapped[str] = mapped_column(default="APPROVED")


class Holiday(Base):
    __tablename__ = "holidays"
    id: Mapped[int] = mapped_column(primary_key=True)
    date: Mapped[dt.date] = mapped_column(unique=True)
    name: Mapped[str]
