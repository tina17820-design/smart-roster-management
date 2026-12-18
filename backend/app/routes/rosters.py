import csv
import datetime as dt
import io
from collections import Counter

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import models as m, schemas as sc
from app.routes.crud import as_dict, fetch, get_db
from app.services.rules import Context
from app.services.scheduler import generate
from app.services.validator import suggest_cover, validate

router = APIRouter(prefix="/api/rosters", tags=["rosters"])


def find(s: Session, year: int, month: int):
    roster = s.scalar(select(m.Roster).where(m.Roster.year == year, m.Roster.month == month))
    if roster is None:
        raise HTTPException(404, "No roster for this month yet.")
    return roster


def payload(s: Session, roster):
    """Validate on every read, so the screen never shows stale coverage."""
    conflicts = validate(s, roster)
    s.commit()
    ctx = Context(s, roster.year, roster.month)
    covered = {}
    for x in roster.entries:
        if x.status == "WORK" and x.employee_id in ctx.employees and (x.employee_id, x.date) not in ctx.absent:
            for c in x.coverage:
                if (x.employee_id, c.process_id) in ctx.eligible:
                    covered.setdefault((c.process_id, x.date), []).append(x.employee_id)
    missed = Counter(c.employee_id for c in conflicts if c.kind == "PREFERENCE")
    return {
        "fairness": {"total": sum(missed.values()), "max": max(missed.values(), default=0),
                     "people": len(missed), "missed": dict(missed)},
        "approvals": [{"pod_id": a.pod_id, "approved_by": a.approved_by, "approved_at": a.approved_at}
                      for a in roster.approvals],
        "id": roster.id, "year": roster.year, "month": roster.month, "status": roster.status,
        "days": ctx.days,
        "holidays": [d for d in ctx.days if d in ctx.holidays],
        "entries": [{"employee_id": x.employee_id, "date": x.date, "status": x.status, "manual": x.manual,
                     "process_ids": [c.process_id for c in x.coverage]} for x in roster.entries],
        "coverage": [{"process_id": p, "date": d, "required": ctx.required(p, d),
                      "employee_ids": covered.get((p, d), [])}
                     for p in ctx.processes for d in ctx.days],
        "conflicts": [as_dict(c) for c in conflicts],
    }


@router.get("/{year}/{month}")
def read(year: int, month: int, s: Session = Depends(get_db)):
    return payload(s, find(s, year, month))


@router.post("/generate")
def make(body: sc.GenerateIn, s: Session = Depends(get_db)):
    try:
        roster = generate(s, body.year, body.month, from_date=body.from_date)
    except ValueError as err:
        raise HTTPException(422, str(err))
    return payload(s, roster)


@router.put("/{year}/{month}/entries")
def edit(year: int, month: int, body: sc.EntryEdit, s: Session = Depends(get_db)):
    roster = find(s, year, month)
    ctx = Context(s, year, month)
    entry = next((x for x in roster.entries
                  if x.employee_id == body.employee_id and x.date == body.date), None)
    if entry is None:
        raise HTTPException(404, "No roster entry for that employee and date.")
    before = {(c.kind, c.date, c.employee_id, c.process_id): c.message for c in validate(s, roster)}

    ids = []
    if body.status == "WORK":
        ids = body.process_ids
        if ids is None:
            ids = [p for p in ctx.by_employee.get(body.employee_id, [])
                   if ctx.eligible[body.employee_id, p] == "PRIMARY" and ctx.required(p, body.date)]
    entry.status, entry.manual = body.status, True
    owner_pod = ctx.employees[body.employee_id].pod_id if body.employee_id in ctx.employees else None
    for a in [a for a in roster.approvals if a.pod_id == owner_pod]:
        roster.approvals.remove(a)  # the pod lead signed off on a different plan
    entry.coverage.clear()
    s.flush()
    entry.coverage.extend(m.RosterCoverage(process_id=p) for p in set(ids))
    s.flush()

    after = {(c.kind, c.date, c.employee_id, c.process_id): c.message for c in validate(s, roster)}
    impact = {"introduced": [v for k, v in after.items() if after.get(k) != before.get(k)],
              "resolved": [v for k, v in before.items() if k not in after]}
    if body.preview:
        s.rollback()
    else:
        roster.status = "DRAFT"
        s.commit()
    return impact


@router.delete("/{year}/{month}/entries/manual", status_code=204)
def unlock(year: int, month: int, s: Session = Depends(get_db)):
    """Release manual edits so the next generation may change them."""
    for x in find(s, year, month).entries:
        x.manual = False
    s.commit()


@router.get("/{year}/{month}/suggestions")
def suggestions(year: int, month: int, process_id: int, date: sc.dt.date, s: Session = Depends(get_db)):
    fetch(s, m.Process, process_id)
    return suggest_cover(s, find(s, year, month), process_id, date)


def pods_in_use(s: Session):
    return [p for p in s.scalars(select(m.Pod)) if s.scalar(
        select(m.Employee.id).where(m.Employee.pod_id == p.id, m.Employee.active).limit(1))]


@router.post("/{year}/{month}/approvals/{pod_id}")
def approve(year: int, month: int, pod_id: int, acknowledge: bool = False, s: Session = Depends(get_db)):
    """The pod lead signs off on their pod's schedule. No login yet, so the lead is recorded
    as the approver; the screen asks the manager to act on the lead's behalf."""
    roster = find(s, year, month)
    pod = fetch(s, m.Pod, pod_id)
    if pod.lead_id is None:
        raise HTTPException(409, f"{pod.name} has no pod lead. Set one on the Team page.")
    members = {e.id: e for e in s.scalars(select(m.Employee).where(m.Employee.pod_id == pod_id))}
    own = [c for c in validate(s, roster) if c.severity == "CRITICAL" and c.employee_id in members]
    if own and not acknowledge:
        s.commit()
        raise HTTPException(409, f"{len(own)} critical conflicts involve {pod.name} staff, "
                                 f"for example: {own[0].message}")
    roster.approvals[:] = [a for a in roster.approvals if a.pod_id != pod_id]
    roster.approvals.append(m.RosterApproval(pod_id=pod_id, approved_by=pod.lead_id,
                                             approved_at=dt.datetime.now(dt.timezone.utc)))
    s.commit()
    return {"pod_id": pod_id, "approved_by": pod.lead_id}


@router.delete("/{year}/{month}/approvals/{pod_id}", status_code=204)
def revoke(year: int, month: int, pod_id: int, s: Session = Depends(get_db)):
    roster = find(s, year, month)
    roster.approvals[:] = [a for a in roster.approvals if a.pod_id != pod_id]
    roster.status = "DRAFT"
    s.commit()


@router.post("/{year}/{month}/publish")
def publish(year: int, month: int, acknowledge: bool = False, s: Session = Depends(get_db)):
    roster = find(s, year, month)
    approved = {a.pod_id for a in roster.approvals}
    waiting = [p.name for p in pods_in_use(s) if p.id not in approved]
    if waiting:
        raise HTTPException(409, "Waiting for pod lead approval: " + ", ".join(waiting))
    critical = sum(c.severity == "CRITICAL" for c in validate(s, roster))
    if critical and not acknowledge:
        s.commit()
        raise HTTPException(409, f"{critical} critical conflicts remain.")
    roster.status = "PUBLISHED"
    s.commit()
    return {"status": roster.status, "critical": critical}


@router.get("/{year}/{month}/export.csv")
def export(year: int, month: int, s: Session = Depends(get_db)):
    roster = find(s, year, month)
    ctx = Context(s, year, month)
    cells = {(x.employee_id, x.date): x.status for x in roster.entries}
    pods = {p.id: p.name for p in s.scalars(select(m.Pod))}
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["Employee", "Pod", *[d.isoformat() for d in ctx.days]])
    for e, emp in ctx.employees.items():
        name = "'" + emp.name if emp.name[:1] in "=+-@" else emp.name  # no spreadsheet formulas
        w.writerow([name, pods.get(emp.pod_id, ""), *[cells.get((e, d), "") for d in ctx.days]])
    return Response(out.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": f"attachment; filename=roster-{year}-{month:02}.csv"})
