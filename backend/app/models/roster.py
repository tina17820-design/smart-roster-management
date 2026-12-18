import datetime as dt

from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Roster(Base):
    __tablename__ = "rosters"
    __table_args__ = (UniqueConstraint("year", "month"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    year: Mapped[int]
    month: Mapped[int]
    status: Mapped[str] = mapped_column(default="DRAFT")  # DRAFT / PUBLISHED
    entries: Mapped[list["RosterEntry"]] = relationship(cascade="all, delete-orphan")
    conflicts: Mapped[list["Conflict"]] = relationship(cascade="all, delete-orphan")
    approvals: Mapped[list["RosterApproval"]] = relationship(cascade="all, delete-orphan")


class RosterEntry(Base):
    __tablename__ = "roster_entries"
    __table_args__ = (UniqueConstraint("roster_id", "employee_id", "date"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    roster_id: Mapped[int] = mapped_column(ForeignKey("rosters.id", ondelete="CASCADE"))
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"))
    date: Mapped[dt.date]
    status: Mapped[str]  # WORK, WEEKLY_OFF, HOLIDAY, LEAVE, COMP_OFF, UNAVAILABLE
    manual: Mapped[bool] = mapped_column(default=False)  # manager edit; kept on regeneration
    coverage: Mapped[list["RosterCoverage"]] = relationship(cascade="all, delete-orphan")


class RosterCoverage(Base):
    """Which processes a working employee actually covers on that day."""
    __tablename__ = "roster_coverage"
    __table_args__ = (UniqueConstraint("entry_id", "process_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    entry_id: Mapped[int] = mapped_column(ForeignKey("roster_entries.id", ondelete="CASCADE"))
    process_id: Mapped[int] = mapped_column(ForeignKey("processes.id", ondelete="CASCADE"))


class Conflict(Base):
    __tablename__ = "conflicts"
    id: Mapped[int] = mapped_column(primary_key=True)
    roster_id: Mapped[int] = mapped_column(ForeignKey("rosters.id", ondelete="CASCADE"))
    severity: Mapped[str]  # CRITICAL (mandatory rule) / WARNING (preference, fairness)
    kind: Mapped[str]
    date: Mapped[dt.date | None]
    employee_id: Mapped[int | None]
    process_id: Mapped[int | None]
    message: Mapped[str]


class RosterApproval(Base):
    """A pod lead's sign-off on their pod's part of a roster."""
    __tablename__ = "roster_approvals"
    __table_args__ = (UniqueConstraint("roster_id", "pod_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    roster_id: Mapped[int] = mapped_column(ForeignKey("rosters.id", ondelete="CASCADE"))
    pod_id: Mapped[int] = mapped_column(ForeignKey("pods.id", ondelete="CASCADE"))
    approved_by: Mapped[int] = mapped_column(ForeignKey("employees.id"))
    approved_at: Mapped[dt.datetime] = mapped_column(default=lambda: dt.datetime.now(dt.timezone.utc))
