"""Sample data: 32 employees, 4 pods, 20 brands (16 single-resource, 4 shared)."""
import datetime as dt
import sys

from app import models as m
from app.database import Base, DATABASE_URL, init_db, make_session

NAMES = """Aarav Sharma,Diya Patel,Vivaan Rao,Ananya Iyer,Aditya Nair,Isha Gupta,Kabir Singh,Meera Joshi,
Rohan Das,Saanvi Menon,Arjun Reddy,Kavya Pillai,Dev Malhotra,Riya Kapoor,Nikhil Verma,Tara Bose,
Yash Kulkarni,Neha Shetty,Imran Khan,Priya Chawla,Sahil Mehta,Zoya Ali,Varun Bhat,Pooja Desai,
Harsh Agarwal,Sneha Ghosh,Manav Sethi,Lavanya Krishnan,Farhan Qureshi,Aditi Saxena,Kunal Jain,Ritika Sen"""

A, H, S = "ALL_DAYS", "EXCEPT_HOLIDAYS", "EXCEPT_SUNDAYS_AND_HOLIDAYS"
SINGLE = [("Aurora Skincare", A), ("BrewCraft", S), ("CasaNest", H), ("DailyGreens", A),
          ("EverFit", S), ("FurTales", H), ("GlowRoot", S), ("HomeSpice", S),
          ("Indigo Loom", H), ("JoyToys", S), ("KettleCo", S), ("LumaWear", H),
          ("MintLeaf", S), ("NestBaby", A), ("OakDesk", S), ("PureSip", H)]


def build(s):
    pods = [m.Pod(name=f"Pod {n}") for n in ("Alpha", "Bravo", "Charlie", "Delta")]
    s.add_all(pods)
    s.flush()
    emps = []
    for i, name in enumerate(x.strip() for x in NAMES.split(",")):
        emps.append(m.Employee(name=name, email=name.lower().replace(" ", ".") + "@example.com",
                               pod_id=pods[i // 8].id, preferred_off=(6, 5, 0, 6)[i % 4],
                               weekly_offs=1))
    s.add_all(emps)
    s.flush()
    for i, pod in enumerate(pods):
        pod.lead_id = emps[i * 8].id

    def brand(name, calendar, procs, priority=1):
        b = m.Brand(name=name, priority=priority)
        s.add(b)
        s.flush()
        s.add(m.OperatingRule(brand_id=b.id, calendar=calendar, min_staff=1))
        out = {}
        for pname, effort in procs:
            out[pname] = m.Process(brand_id=b.id, name=pname, effort=effort)
            s.add(out[pname])
        s.flush()
        return b, out

    def assign(e, p, role="PRIMARY"):
        s.add(m.Assignment(employee_id=emps[e].id, process_id=p.id, role=role))

    def override(b, p, calendar, staff=1, weekday=None):
        s.add(m.OperatingRule(brand_id=b.id, process_id=p.id, calendar=calendar,
                              min_staff=staff, weekday=weekday))

    # Non-leads are the dedicated owners; pod mates back each other up.
    non_leads = [i for i in range(32) if i % 8]
    owners = non_leads[:16]
    for n, ((name, calendar), owner) in enumerate(zip(SINGLE, owners)):
        _, ps = brand(name, calendar, [("CS", 0.45), ("NDR", 0.2)], priority=2 if calendar == A else 1)
        backups = [non_leads[16 + n % 12]]                # a floater
        backups.append((owner // 8) * 8)                   # plus the pod lead
        if calendar == S:
            emps[owner].preferred_off = 6
        for p in ps.values():
            assign(owner, p)
            for b in backups:
                assign(b, p, "BACKUP")

    pool = non_leads[16:]  # 12 people for the shared brands
    # Zenkart: one process each, CS runs 365 days, ACC and NDR do not.
    b, ps = brand("Zenkart", H, [("CS", 0.6), ("ACC", 0.5), ("NDR", 0.4)], priority=3)
    override(b, ps["CS"], A)
    override(b, ps["ACC"], S)
    ps["NDR"].shift = "EVENING"  # delivery exceptions are worked after the customer day
    for e, name in zip(pool[0:3], ("CS", "ACC", "NDR")):
        assign(e, ps[name])
    assign(pool[1], ps["CS"], "BACKUP")
    assign(pool[2], ps["CS"], "BACKUP")
    assign(pool[0], ps["NDR"], "BACKUP")
    assign(8, ps["ACC"], "BACKUP")
    assign(pool[10], ps["CS"], "BACKUP")  # a 365-day process needs a deeper bench
    assign(16, ps["NDR"], "BACKUP")   # an evening backup who owns nothing on another shift
    # UrbanThread: three people share CS; two needed, three on Mondays.
    b, ps = brand("UrbanThread", A, [("CS", 0.55), ("RETENTION", 0.3)], priority=3)
    override(b, ps["CS"], A, 2)
    override(b, ps["CS"], A, 3, weekday=0)
    for e in pool[3:6]:
        assign(e, ps["CS"])
    assign(pool[3], ps["RETENTION"])
    assign(pool[4], ps["RETENTION"], "BACKUP")
    assign(16, ps["CS"], "BACKUP")
    # VitaBox: two people, separate processes.
    _, ps = brand("VitaBox", H, [("CS", 0.55), ("ACC", 0.45)], priority=2)
    ps["ACC"].shift = "EVENING"  # abandoned carts convert best in the evening
    assign(pool[6], ps["CS"])
    assign(pool[7], ps["ACC"])
    assign(pool[7], ps["CS"], "BACKUP")
    assign(pool[6], ps["ACC"], "BACKUP")
    assign(24, ps["CS"], "BACKUP")    # shifts stop the two owners covering each other,
    assign(8, ps["ACC"], "BACKUP")    # so pod leads back up both processes
    # Wanderlite: two people share CS, no outside backup.
    _, ps = brand("Wanderlite", S, [("CS", 0.5), ("NDR", 0.3)])
    assign(pool[8], ps["CS"])
    assign(pool[9], ps["CS"])
    assign(pool[9], ps["NDR"])
    assign(pool[8], ps["NDR"], "BACKUP")

    s.add_all([m.Holiday(date=dt.date(2027, 1, 1), name="New Year's Day"),
               m.Holiday(date=dt.date(2027, 1, 26), name="Republic Day")])
    for e, a, b_, kind in [(1, 12, 14, "LEAVE"), (11, 5, 5, "COMP_OFF"), (pool[3], 18, 20, "LEAVE")]:
        s.add(m.Leave(employee_id=emps[e].id, start_date=dt.date(2027, 1, a),
                      end_date=dt.date(2027, 1, b_), kind=kind))
    s.commit()


if __name__ == "__main__":
    from app.services.scheduler import generate

    engine, Session = make_session(DATABASE_URL)
    Base.metadata.drop_all(engine)
    init_db(engine)
    with Session() as s:
        build(s)
        roster = generate(s, 2027, 1)
        crit = [c for c in roster.conflicts if c.severity == "CRITICAL"]
        print(f"entries={len(roster.entries)} critical={len(crit)} warnings={len(roster.conflicts) - len(crit)}")
        for c in crit[:25]:
            print(" ", c.kind, c.message)
