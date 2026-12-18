# Approach Note – Smart Roster Management System

The main challenge in roster management is not displaying a calendar. It is deciding who should cover each process when employee availability, weekly offs, planned leave and client-specific working calendars overlap.

- **Data model:** Employees are linked to processes through assignments marked as primary or backup. This supports both dedicated brand ownership and shared process coverage.
- **Roster generation:** Google OR-Tools CP-SAT is used to optimise monthly schedules. The model considers employee availability, workload capacity, shift compatibility and weekly rest while prioritising required coverage. If full coverage is not possible, the system can still produce a roster and report the remaining gaps.
- **Validation:** A separate validation layer checks the generated roster and manual changes, identifying coverage gaps and scheduling conflicts.
- **Shifts and preferences:** The scheduler considers process shifts and limits employees to one shift per day. Missed preferred weekly offs carry increasing penalties to encourage fairer distribution.
- **Approval workflow:** Pod leads review and approve their pod's roster. Changes invalidate existing approvals, and publishing requires all required approvals.
- **Regeneration:** When a roster is regenerated, past dates and manual edits are preserved while the optimiser attempts to minimise unnecessary changes.
- **Architecture:** The application uses React and Tailwind CSS for the frontend, FastAPI for backend services, SQLite for data storage, and OR-Tools for scheduling. It is packaged as a single deployable container.

### Why use optimisation instead of a greedy approach?

A greedy scheduler makes decisions one at a time. Assigning an employee to one process early in the week could leave another brand without coverage later. CP-SAT evaluates scheduling decisions across the planning horizon, allowing it to balance competing constraints. The separate validator and cover recommendations help make the resulting decisions easier to understand.
