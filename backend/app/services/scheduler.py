"""Monthly roster generation with OR-Tools CP-SAT.

Hard: absences, qualification, workload capacity, one shift per person per day,
max 6 consecutive days, weekly rest.
Soft, by weight: coverage (dominant) > stability on regeneration > backup use > preferences,
where preferences are shared out by minimising the worst-hit person first.
Coverage is soft so an impossible month still yields a roster; every shortfall is then
reported by the validator.
"""
import datetime as dt
import os

from ortools.sat.python import cp_model
from sqlalchemy import select

from app import models as m
from app.services.rules import MAX_CONSECUTIVE_DAYS, Context
from app.services.validator import validate

W_SHORTFALL = 10_000   # per missing person, times brand priority
W_CHANGE = 60          # work/off flipped against the existing roster
W_BACKUP = 2           # a backup covering (cheaper than ignoring a preference)
W_IDLE = 15            # a scheduled rest day beyond the entitlement
W_PREFERENCE = 10      # preferred weekly off not given
W_FAIRNESS = 8         # times (misses squared): a 5th miss costs far more than a 1st
LOOKAHEAD_DAYS = 7     # plan into next month, so month-end does not strand it
W_LOOKAHEAD = 500      # per missing person on a look-ahead day (those days are not saved)


def day_off_for(ctx, employee_id, day):
    """A public holiday on which none of the employee's own (primary) processes runs."""
    return day in ctx.holidays and not any(
        ctx.eligible[employee_id, p] == "PRIMARY" and ctx.required(p, day)
        for p in ctx.by_employee[employee_id])


def generate(s, year: int, month: int, time_limit: float | None = None, from_date: dt.date | None = None):
    """Create or regenerate a month. Days before from_date and manual edits are frozen."""
    ctx = Context(s, year, month)
    roster = s.scalar(select(m.Roster).where(m.Roster.year == year, m.Roster.month == month))
    old = {(x.employee_id, x.date): x for x in roster.entries} if roster else {}

    horizon = ctx.days + [ctx.days[-1] + dt.timedelta(i) for i in range(1, LOOKAHEAD_DAYS + 1)]
    weeks = {}
    for d in horizon:
        weeks.setdefault(d.isocalendar()[:2], []).append(d)

    model = cp_model.CpModel()
    work, cover, cost = {}, {}, []

    for e, emp in ctx.employees.items():
        for d in horizon:
            w = work[e, d] = model.new_bool_var(f"w{e}_{d}")
            prev = old.get((e, d))
            blocked = (e, d) in ctx.absent or not ctx.has_work(e, d)
            frozen = bool(prev and not blocked and (prev.manual or (from_date and d < from_date)))
            if blocked:
                model.add(w == 0)
            elif frozen:
                model.add(w == int(prev.status == "WORK"))
            elif prev:
                model.add_hint(w, prev.status == "WORK")
                cost.append(W_CHANGE * (1 - w if prev.status == "WORK" else w))

            load = []
            for p in ctx.by_employee[e]:
                if not ctx.required(p, d):
                    continue
                c = cover[e, p, d] = model.new_bool_var(f"c{e}_{p}_{d}")
                model.add_implication(c, w)
                if ctx.eligible[e, p] == "PRIMARY":
                    # Owners handle their processes when in. A primary in a second shift is
                    # a configuration conflict (the validator flags it), so it is not forced.
                    if not frozen and ctx.shift(p) == ctx.main_shift[e]:
                        model.add_implication(w, c)
                else:
                    cost.append(W_BACKUP * c)
                if frozen:
                    model.add(c == int(any(x.process_id == p for x in prev.coverage)))
                load.append(round(ctx.processes[p].effort * 100) * c)
            if load and not frozen:
                model.add(sum(load) <= round(emp.capacity * 100))
            if not frozen:  # one shift per person per day
                by_shift = {}
                for p in ctx.by_employee[e]:
                    if (e, p, d) in cover:
                        by_shift.setdefault(ctx.shift(p), []).append(cover[e, p, d])
                if len(by_shift) > 1:
                    used = []
                    for sh, vars_ in by_shift.items():
                        u = model.new_bool_var(f"u{e}_{d}_{sh}")
                        for c in vars_:
                            model.add_implication(c, u)
                        used.append(u)
                    model.add(sum(used) <= 1)

        # No more than 6 working days in any 7, including the end of last month.
        first = ctx.days[0]
        timeline = [int((e, first - dt.timedelta(i)) in ctx.worked_before)
                    for i in range(MAX_CONSECUTIVE_DAYS, 0, -1)] + [work[e, d] for d in horizon]
        for i in range(len(timeline) - MAX_CONSECUTIVE_DAYS):
            model.add(sum(timeline[i:i + MAX_CONSECUTIVE_DAYS + 1]) <= MAX_CONSECUTIVE_DAYS)

        # Weekly rest. Closed days count towards it. Part-weeks are pro-rated.
        for week in weeks.values():
            rest = emp.weekly_offs * len(week) // 7
            off = len(week) - sum(work[e, d] for d in week)
            model.add(off >= rest)
            idle = model.new_int_var(0, 7, f"idle{e}_{week[0]}")
            closed = sum(1 for d in week if not ctx.has_work(e, d) or (e, d) in ctx.absent
                         or day_off_for(ctx, e, d))
            model.add(idle >= off - max(rest, closed))
            cost.append(W_IDLE * idle)

        for d in horizon:
            if day_off_for(ctx, e, d):
                cost.append(W_IDLE * work[e, d])  # come in on a holiday only if needed

        if emp.preferred_off is not None:
            in_month = []
            for d in horizon:
                if d.weekday() == emp.preferred_off and (e, d) not in ctx.absent:
                    cost.append(W_PREFERENCE * work[e, d])
                    if d <= ctx.days[-1]:
                        in_month.append(work[e, d])
            if in_month:
                # Convex cost without multiplication: the k-th miss costs (2k-1) units, so
                # 3 misses cost 9 but spread over three people they cost 3. Easier to solve
                # than squaring, and the solver fills the cheap steps first by itself.
                steps = [model.new_bool_var(f"miss{e}_{k}") for k in range(1, len(in_month) + 1)]
                model.add(sum(steps) == sum(in_month))
                for k, step in enumerate(steps, start=1):
                    cost.append(W_FAIRNESS * (2 * k - 1) * step)

    for p, proc in ctx.processes.items():
        for d in horizon:
            need = ctx.required(p, d)
            if not need:
                continue
            short = model.new_int_var(0, need, f"s{p}_{d}")
            model.add(sum(cover[e, p, d] for e in ctx.by_process[p]) + short >= need)
            weight = W_SHORTFALL if d <= ctx.days[-1] else W_LOOKAHEAD
            cost.append(weight * ctx.brands[proc.brand_id].priority * short)

    model.minimize(sum(cost))
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = time_limit or float(os.getenv("SOLVER_SECONDS", "20"))
    # A portfolio of several search strategies matters more than cores: on one CPU core,
    # 4+ workers solve the sample month in ~7s, while a single worker often misses the gaps.
    solver.parameters.num_workers = max(4, int(os.getenv("SOLVER_WORKERS", "8")))
    solver.parameters.random_seed = 42
    result = solver.solve(model)
    if result == cp_model.UNKNOWN:
        raise ValueError("The solver ran out of time before finding a roster. Raise SOLVER_SECONDS.")
    if result not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        # Only frozen or manual days that break a hard rule can cause this.
        raise ValueError("No roster satisfies the hard rules. Check manual edits for "
                         "excess consecutive days or missing weekly offs.")

    if roster is None:
        roster = m.Roster(year=year, month=month)
        s.add(roster)
    roster.status = "DRAFT"
    manual = {k for k, x in old.items() if x.manual}
    roster.entries.clear()
    roster.approvals.clear()  # a new plan needs fresh sign-off
    s.flush()
    for e, emp in ctx.employees.items():
        for d in ctx.days:
            if solver.value(work[e, d]):
                status = "WORK"
            elif (e, d) in ctx.absent:
                status = ctx.absent[e, d]
            elif day_off_for(ctx, e, d):
                status = "HOLIDAY"
            else:
                status = "WEEKLY_OFF"
            entry = m.RosterEntry(employee_id=e, date=d, status=status, manual=(e, d) in manual)
            entry.coverage = [m.RosterCoverage(process_id=p) for p in ctx.by_employee[e]
                              if (e, p, d) in cover and solver.value(cover[e, p, d])]
            roster.entries.append(entry)
    s.flush()
    validate(s, roster)
    s.commit()
    return roster
