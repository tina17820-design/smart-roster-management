from fastapi import HTTPException
from sqlalchemy import select

from app import models as m, schemas as sc
from app.routes.crud import crud


def owned_shifts(s, employee_id, skip_assignment=None):
    rows = s.execute(select(m.Process.name, m.Process.shift).join(m.Assignment).where(
        m.Assignment.employee_id == employee_id, m.Assignment.role == "PRIMARY",
        m.Assignment.id != (skip_assignment or 0)))
    return list(rows)


def check_process(s, process, item_id):
    if item_id is None:
        return
    current = s.get(m.Process, item_id)
    if current is None or current.shift == process.shift:
        return
    for a in s.scalars(select(m.Assignment).where(m.Assignment.process_id == item_id,
                                                   m.Assignment.role == "PRIMARY")):
        others = {sh for _, sh in owned_shifts(s, a.employee_id, a.id)}
        if others - {process.shift}:
            name = s.get(m.Employee, a.employee_id).name
            raise HTTPException(409, f"{name} owns another process on a different shift. "
                                     "A person can own only one shift; make one a backup first.")


def check_rule(s, rule, item_id):
    """Reject rules the scheduler would otherwise silently ignore."""
    if rule.process_id is not None:
        process = s.get(m.Process, rule.process_id)
        if process is None or process.brand_id != rule.brand_id:
            raise HTTPException(409, "That process does not belong to this brand.")
    R = m.OperatingRule
    same = select(R.id).where(R.brand_id == rule.brand_id, R.process_id == rule.process_id,
                              R.weekday == rule.weekday, R.id != (item_id or 0))
    if s.scalar(same.limit(1)) is not None:
        raise HTTPException(409, "A rule for this already exists. Edit it instead.")

routers = [
    crud("brands", m.Brand, sc.BrandIn),
    crud("processes", m.Process, sc.ProcessIn, check=check_process),
    crud("rules", m.OperatingRule, sc.RuleIn, check=check_rule),
]
