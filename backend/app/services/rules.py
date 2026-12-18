"""Calendar and data loading shared by the scheduler and the validator."""
import calendar as cal
import datetime as dt

from sqlalchemy import select

from app import models as m

MAX_CONSECUTIVE_DAYS = 6


class Context:
    def __init__(self, s, year: int, month: int):
        self.year, self.month = year, month
        self.days = [dt.date(year, month, d) for d in range(1, cal.monthrange(year, month)[1] + 1)]
        self.employees = {e.id: e for e in s.scalars(select(m.Employee).where(m.Employee.active))}
        self.brands = {b.id: b for b in s.scalars(select(m.Brand))}
        self.processes = {p.id: p for p in s.scalars(select(m.Process))}
        self.holidays = {h.date for h in s.scalars(select(m.Holiday))}
        self.eligible = {}  # (employee_id, process_id) -> role
        for a in s.scalars(select(m.Assignment)):
            if a.employee_id in self.employees:
                self.eligible[a.employee_id, a.process_id] = a.role
        self.main_shift = {}  # the shift an employee's own (primary) processes mostly run in
        for e in self.employees:
            effort = {}
            for (x, p), role in self.eligible.items():
                if x == e and role == "PRIMARY":
                    sh = self.processes[p].shift
                    effort[sh] = effort.get(sh, 0) + self.processes[p].effort
            self.main_shift[e] = max(effort, key=effort.get) if effort else None
        self.by_employee = {e: [p for (x, p) in self.eligible if x == e] for e in self.employees}
        self.by_process = {p: [e for (e, x) in self.eligible if x == p] for p in self.processes}

        self.base_rules, self.day_rules = {}, {}
        for r in s.scalars(select(m.OperatingRule)):
            key = (r.brand_id, r.process_id)
            if r.weekday is None:
                self.base_rules[key] = r
            else:
                self.day_rules[key + (r.weekday,)] = r.min_staff

        self.absent = {}  # (employee_id, date) -> status
        for a in s.scalars(select(m.Availability)):
            self.absent[a.employee_id, a.date] = "UNAVAILABLE"
        for lv in s.scalars(select(m.Leave).where(m.Leave.status == "APPROVED")):
            day = lv.start_date
            while day <= lv.end_date:
                self.absent[lv.employee_id, day] = lv.kind
                day += dt.timedelta(1)

        # Tail of last month's roster, so the consecutive-day limit holds across months.
        self.worked_before = set()
        first = self.days[0]
        rows = s.execute(select(m.RosterEntry.employee_id, m.RosterEntry.date).where(
            m.RosterEntry.status == "WORK", m.RosterEntry.date < first,
            m.RosterEntry.date >= first - dt.timedelta(MAX_CONSECUTIVE_DAYS)))
        self.worked_before.update((e, d) for e, d in rows)

    def required(self, process_id: int, day: dt.date) -> int:
        """Minimum staff needed; 0 means the process is closed that day."""
        p = self.processes[process_id]
        key = (p.brand_id, process_id)
        rule = self.base_rules.get(key) or self.base_rules.get((p.brand_id, None))
        calendar, staff = (rule.calendar, rule.min_staff) if rule else ("ALL_DAYS", 1)
        if calendar != "ALL_DAYS" and day in self.holidays:
            return 0
        if calendar == "EXCEPT_SUNDAYS_AND_HOLIDAYS" and day.weekday() == 6:
            return 0
        brand_wide = self.day_rules.get((p.brand_id, None, day.weekday()), staff)
        return self.day_rules.get(key + (day.weekday(),), brand_wide)

    def has_work(self, employee_id: int, day: dt.date) -> bool:
        return any(self.required(p, day) for p in self.by_employee[employee_id])

    def label(self, process_id: int) -> str:
        p = self.processes[process_id]
        tag = "" if p.shift == "GENERAL" else f" ({p.shift.title()})"
        return f"{self.brands[p.brand_id].name} {p.name}{tag}"

    def shift(self, process_id: int) -> str:
        return self.processes[process_id].shift

    def weeks(self):
        out = {}
        for d in self.days:
            out.setdefault(d.isocalendar()[1], []).append(d)
        return list(out.values())
