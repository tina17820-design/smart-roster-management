"""Independent check of a stored roster. Trusts nothing the scheduler or a manager did."""
import datetime as dt
from collections import defaultdict

from app import models as m
from app.services.rules import MAX_CONSECUTIVE_DAYS, Context


def validate(s, roster):
    ctx = Context(s, roster.year, roster.month)
    found, covered, status = [], defaultdict(set), {}

    def flag(severity, kind, message, date=None, employee_id=None, process_id=None):
        found.append(m.Conflict(severity=severity, kind=kind, message=message, date=date,
                                employee_id=employee_id, process_id=process_id))

    for x in roster.entries:
        e, d = x.employee_id, x.date
        emp = ctx.employees.get(e)
        if emp is None:
            continue  # deactivated: their cover no longer counts
        status[e, d] = x.status
        if x.status != "WORK":
            continue
        if (e, d) in ctx.absent:
            flag("CRITICAL", "WORKING_WHILE_ABSENT",
                 f"{emp.name} is rostered on {d} but is {ctx.absent[e, d]}", d, e)
            continue
        load, shifts = 0, set()
        for c in x.coverage:
            p = c.process_id
            if (e, p) not in ctx.eligible:
                flag("CRITICAL", "NOT_QUALIFIED", f"{emp.name} is not assigned to {ctx.label(p)}", d, e, p)
                continue
            if ctx.required(p, d):
                covered[p, d].add(e)
                load += ctx.processes[p].effort
                shifts.add(ctx.shift(p))
        if len(shifts) > 1:
            flag("CRITICAL", "SHIFT_CLASH",
                 f"{emp.name} is rostered on {' and '.join(sorted(shifts))} work on {d}", d, e)
        if load > emp.capacity + 1e-9:
            flag("CRITICAL", "OVERLOAD",
                 f"{emp.name} has {load:.0%} workload on {d} (limit {emp.capacity:.0%})", d, e)

    for p in ctx.processes:
        for d in ctx.days:
            need, have = ctx.required(p, d), len(covered[p, d])
            if have < need:
                kind = "NO_COVERAGE" if have == 0 else "UNDERSTAFFED"
                flag("CRITICAL", kind, f"{ctx.label(p)} on {d}: {have} of {need} required", d, process_id=p)

    for e, emp in ctx.employees.items():
        owned = {ctx.shift(p) for p in ctx.by_employee[e] if ctx.eligible[e, p] == "PRIMARY"}
        if len(owned) > 1:
            flag("CRITICAL", "SHIFT_CONFIG",
                 f"{emp.name} owns processes on different shifts ({', '.join(sorted(owned))}); "
                 "make one a backup or change its shift", None, e)
    for e, emp in ctx.employees.items():
        run = 0
        while (e, ctx.days[0] - dt.timedelta(run + 1)) in ctx.worked_before:
            run += 1
        for d in ctx.days:
            run = run + 1 if status.get((e, d)) == "WORK" else 0
            if run == MAX_CONSECUTIVE_DAYS + 1:
                flag("CRITICAL", "TOO_MANY_DAYS", f"{emp.name} works more than {MAX_CONSECUTIVE_DAYS} days in a row", d, e)
            if status.get((e, d)) == "WORK" and d.weekday() == emp.preferred_off:
                flag("WARNING", "PREFERENCE", f"{emp.name} works on preferred off day {d}", d, e)
        for week in ctx.weeks():
            rest = emp.weekly_offs * len(week) // 7
            off = sum(status.get((e, d)) != "WORK" for d in week)
            if off < rest:
                flag("CRITICAL", "NO_WEEKLY_OFF",
                     f"{emp.name} gets {off} of {rest} days off in week of {week[0]}", week[0], e)

    roster.conflicts.clear()
    roster.conflicts.extend(found)
    s.flush()
    return found


def suggest_cover(s, roster, process_id: int, date: dt.date):
    """Rank people who could close a gap, saying what each option would cost."""
    ctx = Context(s, roster.year, roster.month)
    entries = {(x.employee_id, x.date): x for x in roster.entries}
    worked = {k for k, x in entries.items() if x.status == "WORK"} | ctx.worked_before
    brand = ctx.processes[process_id].brand_id
    out = []
    for e, emp in ctx.employees.items():
        x = entries.get((e, date))
        now = {c.process_id for c in x.coverage} if x and x.status == "WORK" else set()
        if (e, date) in ctx.absent or process_id in now:
            continue
        notes, blocked = [], False
        role = ctx.eligible.get((e, process_id))
        if role is None:
            if not any(ctx.processes[p].brand_id == brand for p in ctx.by_employee[e]):
                continue
            notes.append("needs a backup assignment for this process")
        other = {ctx.shift(p) for p in now} - {ctx.shift(process_id)}
        if other:
            notes.append(f"already on the {', '.join(sorted(o.lower() for o in other))} shift that day")
            blocked = True
        load = sum(ctx.processes[p].effort for p in now) + ctx.processes[process_id].effort
        if load > emp.capacity + 1e-9:
            notes.append(f"workload would reach {load:.0%}")
            blocked = True
        if (e, date) not in worked:
            run = 1
            for step in (-1, 1):
                i = 1
                while (e, date + dt.timedelta(step * i)) in worked:
                    run, i = run + 1, i + 1
            notes.append("gives up a day off")
            if run > MAX_CONSECUTIVE_DAYS:
                notes.append(f"would work {run} days in a row")
                blocked = True
        out.append({"employee_id": e, "name": emp.name, "role": role, "feasible": not blocked,
                    "notes": notes, "load": round(load, 2)})
    return sorted(out, key=lambda o: (not o["feasible"], o["role"] is None, len(o["notes"]), o["load"]))
