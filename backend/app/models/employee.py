from sqlalchemy import CheckConstraint, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Pod(Base):
    __tablename__ = "pods"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(unique=True)
    lead_id: Mapped[int | None] = mapped_column(
        ForeignKey("employees.id", use_alter=True, ondelete="SET NULL"))


class Employee(Base):
    __tablename__ = "employees"
    __table_args__ = (CheckConstraint("weekly_offs BETWEEN 1 AND 3"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str]
    email: Mapped[str] = mapped_column(unique=True)
    pod_id: Mapped[int] = mapped_column(ForeignKey("pods.id"))
    weekly_offs: Mapped[int] = mapped_column(default=1)        # rest days per week (mandatory)
    preferred_off: Mapped[int | None]                          # 0=Mon .. 6=Sun (preference)
    capacity: Mapped[float] = mapped_column(default=1.0)       # daily workload limit
    active: Mapped[bool] = mapped_column(default=True)
    pod: Mapped[Pod] = relationship(foreign_keys=[pod_id])
