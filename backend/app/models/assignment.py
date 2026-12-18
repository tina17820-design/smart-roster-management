from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Assignment(Base):
    """Who may work a process. PRIMARY owns it; BACKUP only steps in to close a gap."""
    __tablename__ = "assignments"
    __table_args__ = (UniqueConstraint("employee_id", "process_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id", ondelete="CASCADE"))
    process_id: Mapped[int] = mapped_column(ForeignKey("processes.id", ondelete="CASCADE"))
    role: Mapped[str] = mapped_column(default="PRIMARY")
