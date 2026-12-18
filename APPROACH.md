# Approach note

The hard part is not drawing a calendar but deciding who covers what when offs, leave and client calendars collide.

- **Model:** employees link to processes (not just brands) through assignments marked primary or backup.
- **Generate:** an optimisation model (OR-Tools CP-SAT) treats rest, absence and capacity as fixed rules, and
  coverage as the dominant goal, so an impossible month still produces a roster with its gaps named.
- **Validate:** separate code re-checks whatever is stored, including manual edits.
- **Shifts and fairness:** each process has a shift and nobody works two shifts in a day. Missed preferences cost
  more each time they hit the same person, so they are shared out.
- **Approval:** pod leads sign off their pod's schedule; any later change withdraws that approval; publishing needs all.
- **Change:** regeneration keeps past days and manual edits, and moves as little else as possible.
- **Architecture:** React front end, FastAPI service that also serves it, SQLite. One container to deploy.

**Why not a greedy script?** A day off chosen early can strand a brand later in the week. A solver weighs the whole
month at once. The trade-off is that its choices are harder to explain, which is why the validator and
"Find cover" describe results in plain terms.
