from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

SHIFTS = {"GENERAL": "09:00-18:00", "MORNING": "06:00-14:00", "EVENING": "14:00-22:00"}
CALENDARS = ("ALL_DAYS", "EXCEPT_HOLIDAYS", "EXCEPT_SUNDAYS_AND_HOLIDAYS")


class Process(Base):
    __tablename__ = "processes"
    __table_args__ = (UniqueConstraint("brand_id", "name"), CheckConstraint("effort > 0"))
    id: Mapped[int] = mapped_column(primary_key=True)
    brand_id: Mapped[int] = mapped_column(ForeignKey("brands.id", ondelete="CASCADE"))
    name: Mapped[str]                                      # CS, ACC, NDR, RETENTION, ...
    effort: Mapped[float] = mapped_column(default=0.3)     # share of one person's day
    shift: Mapped[str] = mapped_column(default="GENERAL", server_default="GENERAL")
    brand: Mapped["Brand"] = relationship(back_populates="processes")


class OperatingRule(Base):
    """Brand-wide default (process_id NULL) or a process override.
    weekday NULL = base rule (calendar + min_staff); 0-6 = min_staff for that weekday."""
    __tablename__ = "operating_rules"
    __table_args__ = (CheckConstraint("min_staff >= 0"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    brand_id: Mapped[int] = mapped_column(ForeignKey("brands.id", ondelete="CASCADE"))
    process_id: Mapped[int | None] = mapped_column(ForeignKey("processes.id", ondelete="CASCADE"))
    weekday: Mapped[int | None]
    calendar: Mapped[str] = mapped_column(default="ALL_DAYS")
    min_staff: Mapped[int] = mapped_column(default=1)
