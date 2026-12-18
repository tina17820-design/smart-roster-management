# Smart Roster Management System

Plans, generates, validates and edits monthly rosters for 32 employees, 4 pods and 20 brands.

**Stack:** React + Tailwind · FastAPI · SQLite (SQLAlchemy) · Google OR-Tools CP-SAT

## Run it

```bash
cd frontend && npm ci && npm run build
cd ../backend && pip install -r requirements-dev.txt
uvicorn app.main:app --reload        # http://localhost:8000
python -m pytest                     # 22 tests, about 1.5 minutes (each one solves a month)
```

Sample data for January 2027 is loaded when the database is empty. `python seed.py` rebuilds it (this erases all data).
For front-end development run `npm run dev` in `frontend/`; it proxies `/api` to port 8000. API docs: `/docs`.
Settings are environment variables, listed in `.env.example`.

## Deploy (Render)

1. Push this folder to a GitHub repository.
2. In Render choose **New > Blueprint** and select the repository. `render.yaml` and `Dockerfile` do the rest.

The Docker image contains the sample database, so the app starts instantly. On a free instance the disk is
temporary: changes are lost on restart and the sample data returns. Regenerating a roster on a very small
instance can be slow; raise `SOLVER_SECONDS` if you see a time-out message.
For lasting records attach a disk and set `DATABASE_URL`, or move to a hosted database.

## Assumptions

- A weekly off is mandatory (default 1 per week, pro-rated for part weeks). Nobody works more than 6 days in a row.
- Coverage is more important than preferences. If coverage cannot be met, the slot is flagged and never shown as covered.
- Each process runs in one shift: General 09:00-18:00, Morning 06:00-14:00 or Evening 14:00-22:00. Nobody can work
  two different shifts on the same day. A person may own (be primary on) processes in one shift only; backups can
  be on any shift. The app rejects assignments that break this and flags any that slip through.
- Within a shift, overlapping work is limited by workload: each process has a share of a day and each person a
  daily capacity.
- Pod leads approve their pod's schedule before publishing. There is no login, so the manager records the
  approval on the lead's behalf and the lead is stored as the approver.
- A backup steps in only when needed. A primary who is working handles all their open processes.
- Minimum staffing counts people assigned to that process.
- Leave counts only once approved. Comp-offs are entered by the manager, not earned automatically.
- Sample holidays: 1 and 26 January 2027. All names and brands are fictional.

## Known limits

- No login or roles. Anyone with the URL can edit, publish or reset.
- The only preference is the preferred weekly-off day. Fairness is balanced within a month, not carried across months.
- Approval is a recorded sign-off, not a login. Anyone with the URL could click Approve.
- Shifts are whole-day: no part-day splits, handovers or travel time between shifts.
- Generation needs CPU. Solving the sample month takes about 4 seconds on 2 cores and about 7 seconds on a single core
  with 4+ solver workers. A very small free host may take much longer.
- Rules and assignments have no effective dates, so changing one also re-checks earlier months.
- Deactivating someone removes them from a month when it is regenerated.

## How I think

### 1. How are employees, brands, processes and pods modelled?
A pod has many employees and one lead. A brand has many processes. `assignments` links employees to processes,
many-to-many, with a role (`PRIMARY` or `BACKUP`). `operating_rules` holds a brand default, optional process
overrides and optional weekday minimums. A roster has one `roster_entries` row per person per day, and
`roster_coverage` records which processes that person covers that day.

### 2. How is a roster generated and checked?
CP-SAT gets a yes/no variable for "person works this day" and "person covers this process this day".
Absences, assignments, capacity, one shift per person per day, weekly rest and the 6-day limit are hard constraints. Missing coverage carries a
very large penalty, weighted by brand priority; changing an existing plan, using backups and ignoring preferences
carry small ones. Missed preferences cost more each time they hit the same person (the 1st costs 1 unit, the 2nd 3,
the 3rd 5), so misses are spread across people. On the sample data this cut missed preferred offs from 63 (worst
person 5) to 24 (worst person 4). It also looks 7 days into the next month so month-end does not strand it.
A separate validator then re-checks the stored roster, so manual edits are held to the same rules.

### 3. Single-resource brands and shared brands?
Both use the same model; only the number of assignment rows differs. A single-resource brand has one primary and
relies on backups (a pod lead and a floating teammate) for that person's offs and leave. A shared brand can split
processes between primaries or put several on one process.

### 4. The only owner of a brand is unavailable on a required day?
Before regeneration, the validator flags that they are rostered while absent and that each process is uncovered.
"Find cover" lists candidates and what each would cost (lost day off, workload, days in a row). The manager can
assign one, or replan from that date. If nobody can take it, the gap stays flagged.

Example from the sample data: add leave for Diya Patel on 18-20 January. Replanning from the 18th leaves one
slot uncovered, because both Aurora backups are full. Replanning the whole month covers everything, by moving
earlier days off, which is only useful if those days have not happened yet.

### 5. Conflicting requirements or too few people?
Coverage beats preferences. Weekly rest beats coverage. Where demand cannot be met, the solver fills what it can,
favouring higher-priority brands, and every shortfall is listed with the process, date and count. Publishing with
critical conflicts needs explicit confirmation.

### 6. What is automated and what stays with people?
Automated: the daily schedule, backup choice, shift checks, validation and suggestions. Human: approving leave,
adding assignments, changing rules, manual overrides, pod-lead sign-off and publishing. These are commitments to staff and clients, so a
person should own them. Manual edits are preserved on regeneration until explicitly released.

### 7. If the company doubled?
Speed is not the first problem: on the development machine, 64 employees / 40 brands solved in under 2 seconds and
128 / 80 in under 5 (copies of the sample data with no cross-group links, so real data would be harder).
I would move to PostgreSQL, run generation as a background job (a larger month needs more solver time than a web request should wait), add login and pod-level permissions, paginate and
filter the screens, stop re-validating on every page load, and add rule effective dates and migrations.

### 8. With one more week?
Login with roles, so pod-lead approval is a real sign-off by the lead. Then carry fairness across months (who
worked the most Sundays and holidays so far) and add effective dates to rules and assignments, then suggestions that
show the knock-on effect of moving someone off another brand.

## AI assistance
Built with help from Claude (code, tests and a first draft of these notes).
