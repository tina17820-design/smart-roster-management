from fastapi import HTTPException

from app import models as m, schemas as sc
from app.routes.brands import owned_shifts
from app.routes.crud import crud


def check_assignment(s, a, item_id):
    """A person may own processes on one shift only. Backups can be on any shift."""
    if a.role != "PRIMARY":
        return
    process = s.get(m.Process, a.process_id)
    if process is None:
        return  # the foreign key reports it
    clash = [n for n, sh in owned_shifts(s, a.employee_id, item_id) if sh != process.shift]
    if clash:
        raise HTTPException(409, f"They already own {clash[0]} on a different shift than "
                                 f"{process.name} ({process.shift.title()}). Make this a backup, "
                                 "or change one process's shift.")


routers = [crud("assignments", m.Assignment, sc.AssignmentIn, check=check_assignment)]
