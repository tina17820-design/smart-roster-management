import datetime as dt

import pytest
from sqlalchemy import select

from app import models as m
from app.database import init_db, make_session
from app.services.rules import Context
from app.services.scheduler import generate
from app.services.validator import suggest_cover, validate
from seed import build


@pytest.fixture
def s(tmp_path):
    engine, Session = make_session(f"sqlite:///{tmp_path}/t.db")
    init_db(engine)
    with Session() as session:
        build(session)
        yield session


def brand_process(s, brand, name):
    return s.scalar(select(m.Process).join(m.Brand).where(m.Brand.name == brand, m.Process.name == name))


def critical(roster):
    return [c for c in roster.conflicts if c.severity == "CRITICAL"]


def test_dataset_shape(s):
    assert len(s.scalars(select(m.Employee)).all()) >= 30
    owners = {}
    for a, p in s.execute(select(m.Assignment, m.Process).join(m.Process).where(m.Assignment.role == "PRIMARY")):
        owners.setdefault(p.brand_id, set()).add(a.employee_id)
    assert sum(len(v) == 1 for v in owners.values()) / len(owners) == 0.8


def test_operating_calendars(s):
    ctx = Context(s, 2027, 1)
    sunday, holiday = dt.date(2027, 1, 3), dt.date(2027, 1, 26)
    cs, acc, ndr = (brand_process(s, "Zenkart", n).id for n in ("CS", "ACC", "NDR"))
    assert (ctx.required(cs, sunday), ctx.required(acc, sunday), ctx.required(ndr, sunday)) == (1, 0, 1)
    assert (ctx.required(cs, holiday), ctx.required(acc, holiday), ctx.required(ndr, holiday)) == (1, 0, 0)
    ut = brand_process(s, "UrbanThread", "CS").id
    assert ctx.required(ut, dt.date(2027, 1, 4)) == 3  # Monday override
    assert ctx.required(ut, dt.date(2027, 1, 5)) == 2


def test_baseline_has_no_critical_conflicts(s):
    assert critical(generate(s, 2027, 1)) == []


def test_validator_catches_manual_gap_and_suggests_cover(s):
    roster = generate(s, 2027, 1)
    p, day = brand_process(s, "Aurora Skincare", "CS"), dt.date(2027, 1, 20)
    for x in roster.entries:
        if x.date == day and any(c.process_id == p.id for c in x.coverage):
            x.status, x.coverage = "WEEKLY_OFF", []
    validate(s, roster)
    assert any(c.kind == "NO_COVERAGE" and c.process_id == p.id for c in roster.conflicts)
    assert suggest_cover(s, roster, p.id, day)[0]["feasible"]


def test_leave_after_generation_changes_little_and_keeps_past(s):
    before = generate(s, 2027, 1)
    snap = {(x.employee_id, x.date): x.status for x in before.entries}
    p = brand_process(s, "Aurora Skincare", "CS")
    owner = s.scalar(select(m.Assignment.employee_id).where(
        m.Assignment.process_id == p.id, m.Assignment.role == "PRIMARY"))
    start = dt.date(2027, 1, 18)
    s.add(m.Leave(employee_id=owner, start_date=start, end_date=dt.date(2027, 1, 20)))
    s.flush()
    assert any(c.kind == "WORKING_WHILE_ABSENT" for c in validate(s, before))
    after = generate(s, 2027, 1, from_date=start)
    now = {(x.employee_id, x.date): x.status for x in after.entries}
    assert all(now[k] == v for k, v in snap.items() if k[1] < start)
    assert all(now[owner, start + dt.timedelta(i)] == "LEAVE" for i in range(3))
    assert sum(now[k] != v for k, v in snap.items()) < 0.1 * len(snap)
    assert not any(c.kind == "WORKING_WHILE_ABSENT" for c in after.conflicts)


def test_impossible_demand_is_reported_not_hidden(s):
    p, day = brand_process(s, "Wanderlite", "CS"), dt.date(2027, 1, 13)
    for a in s.scalars(select(m.Assignment).where(m.Assignment.process_id == p.id)):
        s.add(m.Leave(employee_id=a.employee_id, start_date=day, end_date=day))
    s.flush()
    roster = generate(s, 2027, 1)
    assert any(c.kind == "NO_COVERAGE" and c.process_id == p.id and c.date == day for c in roster.conflicts)


def test_consecutive_limit_across_months(s):
    generate(s, 2027, 1)
    feb = generate(s, 2027, 2)
    assert not [c for c in feb.conflicts if c.kind in ("TOO_MANY_DAYS", "NO_WEEKLY_OFF")]


def test_month_boundary_does_not_strand_next_month(s):
    generate(s, 2027, 1)
    assert critical(generate(s, 2027, 2)) == []


def test_one_shift_per_person_per_day(s):
    roster = generate(s, 2027, 1)
    ctx = Context(s, 2027, 1)
    assert not [c for c in roster.conflicts if c.kind in ("SHIFT_CLASH", "SHIFT_CONFIG")]
    zen = brand_process(s, "Zenkart", "NDR")
    assert zen.shift == "EVENING"
    for x in roster.entries:
        assert len({ctx.shift(c.process_id) for c in x.coverage}) <= 1


def test_validator_flags_shift_clash_and_config(s):
    roster = generate(s, 2027, 1)
    ndr, cs = brand_process(s, "Zenkart", "NDR"), brand_process(s, "Zenkart", "CS")
    day = dt.date(2027, 1, 12)
    owner = next(x for x in roster.entries if x.date == day and any(c.process_id == ndr.id for c in x.coverage))
    owner.coverage.append(m.RosterCoverage(process_id=cs.id))
    s.flush()
    assert any(c.kind == "SHIFT_CLASH" and c.employee_id == owner.employee_id for c in validate(s, roster))
    link = s.scalar(select(m.Assignment).where(m.Assignment.employee_id == owner.employee_id,
                                               m.Assignment.process_id == cs.id))
    link.role = "PRIMARY"  # now owns an evening and a general process
    s.flush()
    assert any(c.kind == "SHIFT_CONFIG" and c.employee_id == owner.employee_id for c in validate(s, roster))


def test_preferred_offs_are_shared_fairly(s):
    from collections import Counter
    roster = generate(s, 2027, 1)
    missed = Counter(c.employee_id for c in roster.conflicts if c.kind == "PREFERENCE")
    # Before fairness weighting the same data gave 63 misses, 5 for the worst-hit person.
    assert sum(missed.values()) <= 30 and max(missed.values()) <= 4
