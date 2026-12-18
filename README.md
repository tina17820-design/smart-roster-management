# Smart Roster Management System

A browser-based roster management system for managing employees, brands, processes, operational pods, availability, and monthly work schedules.

The system generates monthly rosters while considering employee assignments, staffing requirements, weekly offs, holidays, approved leaves, workload capacity, and scheduling preferences. It also identifies coverage gaps and validates manual changes.

## Live Application

- **Live Demo:** https://smart-roster-wtdv.onrender.com/
- **GitHub Repository:** https://github.com/tina17820-design/smart-roster-management
- **LinkedIn:** https://www.linkedin.com/in/tina-pachpol/

> The deployed application uses fictional sample data. It is intended for demonstration and evaluation. It currently does not include user authentication or role-based access control.

## Features

### 1. Employee and Organization Management
- Manage employees, brands, processes, pods, and pod leads.
- Assign employees to primary and backup responsibilities.
- Support single-owner and shared-brand arrangements.
- Add or update organizational information through the application.

### 2. Availability and Calendar Management
- Manage employee availability, weekly offs, approved leaves, and comp-offs.
- Configure public holidays and scheduling rules.
- Support different operational requirements across processes.
- Account for employee availability during roster generation.

### 3. Monthly Roster Generation
- Generate monthly rosters using a constraint-based scheduling engine.
- Consider staffing requirements, assignments, employee capacity, and availability.
- Distribute preferred weekly offs where possible.
- Avoid assigning an employee to multiple shifts on the same day.
- Identify situations where the available workforce cannot satisfy all requirements.

### 4. Conflict Detection and Validation

The application distinguishes between hard constraints and scheduling preferences.

**Hard constraints include:**
- Employee availability and approved leave.
- Employee assignments and workload capacity.
- Weekly rest requirements.
- Maximum consecutive working days.
- One shift per employee per day.

**Preferences include:**
- Preferred weekly-off days.
- Fair distribution of preferred offs.
- Minimizing unnecessary changes to an existing roster.

Coverage requirements take priority over preferences. When a requirement cannot be satisfied, the system reports the gap instead of incorrectly marking it as covered.

### 5. Manual Changes and Management
- Review roster information through dashboard and management views.
- Make manual roster changes.
- Validate changes against scheduling constraints.
- Review conflicts and coverage information.
- View backup recommendations when an employee is unavailable.
- Support pod-level approval before publishing a roster.

### 6. Reporting
- Dashboard with staffing and roster statistics.
- Coverage and conflict information.
- CSV export for roster data.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | React.js, Tailwind CSS |
| Backend | Python, FastAPI |
| Database | SQLite, SQLAlchemy |
| Scheduling Engine | Google OR-Tools CP-SAT |
| API | REST API |
| Deployment | Docker, Render |
| Testing | Pytest |

## Scheduling Approach

The roster generator uses Google OR-Tools CP-SAT to solve a constraint-based scheduling problem.

It creates decision variables representing whether an employee works on a particular day and whether that employee covers a particular process.

The solver considers:

1. Employee availability and approved absences.
2. Primary and backup process assignments.
3. Required process staffing.
4. Employee workload capacity.
5. Weekly-off requirements.
6. Maximum consecutive working days.
7. Shift restrictions.
8. Preferred weekly-off days.

Hard constraints are enforced wherever feasible. Soft preferences are optimized through penalty costs.

When complete coverage is not possible, the application reports uncovered requirements for management review.

## Sample Organization

The application includes a fictional sample organization with:

- 32 active employees.
- 20 brands.
- 16 single-owner brands.
- 4 shared brands.
- 4 pods with designated pod leads.

The sample organization demonstrates an approximate 80:20 distribution between single-owner and shared brands.

All sample employee and brand information is fictional.

## How the System Handles Different Scenarios

### Single-owner and shared brands

For a single-owner brand, one employee is primarily responsible for its processes. Backup employees can be considered when the primary employee is unavailable.

For shared brands, multiple employees can share responsibilities across processes or support the same process.

### When the primary employee is unavailable

The system checks employee availability and identifies uncovered process requirements. It can suggest backup candidates based on availability and workload.

If no suitable replacement is available, the coverage gap remains visible for management action.

### When staffing is insufficient

The system does not silently assign unavailable employees or claim that every requirement is covered. It reports the uncovered requirements so a manager can review assignments or adjust staffing.

### When a manual change creates a conflict

The application validates roster changes and reports relevant conflicts. Managers can review the impact before deciding how to proceed.

## Running the Project Locally

### Prerequisites

- Python 3.11 or later
- Node.js and npm
- Git

### 1. Clone the repository

```bash
git clone https://github.com/tina17820-design/smart-roster-management.git
cd smart-roster-management
```

### 2. Set up the backend

```bash
cd backend
python -m venv venv
```

Activate the virtual environment.

**Windows PowerShell:**

```powershell
.\venv\Scripts\Activate.ps1
```

Install dependencies:

```bash
pip install -r requirements-dev.txt
```

Start the backend:

```bash
uvicorn app.main:app --reload
```

The API will be available at:

`http://localhost:8000`

API documentation:

`http://localhost:8000/docs`

### 3. Start the frontend

Open another terminal from the project root:

```bash
cd frontend
npm ci
npm run dev
```

Open the local frontend URL shown in the terminal.

### 4. Sample data

The application includes sample data for demonstration. If the database is empty, the application is designed to initialize sample data.

**Important:** Running `python seed.py` rebuilds the sample database and removes existing database data. Use it only when you want to restore the demo dataset.

## Running Tests

From the project root:

```bash
cd backend
python -m pytest -v
```

The test suite is intended to cover API behavior and scheduling logic.

Test results should be verified in the local environment before reporting a passing test count or execution time.

## Deployment

The project includes a `Dockerfile` and `render.yaml` for deployment on Render.

**Live application:** https://smart-roster-wtdv.onrender.com/

Deployment considerations:
- The current deployment uses SQLite.
- Free hosting storage may be temporary. Database changes can be lost after a restart or redeployment.
- Persistent storage or a managed database such as PostgreSQL is recommended for production use.
- The public demo does not currently provide authentication or role-based permissions. Do not use it for confidential employee information.

## Design Decisions and Trade-offs

- **Coverage before preferences:** Required staffing is more important than preferred weekly offs.
- **Constraint-based scheduling:** OR-Tools handles multiple scheduling rules together.
- **Human control:** Managers can review conflicts and make manual adjustments rather than relying entirely on automatic scheduling.
- **Visible gaps:** Unsolvable staffing requirements are reported rather than hidden.
- **Configurable organization:** Brands, pods, processes, and assignments can be managed through the application.

## Limitations

The current implementation has some limitations:

- No login system or role-based access control.
- Pod approval is recorded as a management sign-off, not authenticated approval by the pod lead.
- Weekly-off fairness is optimized within the generated month, not across multiple months.
- Preferred weekly-off days are considered, but not every preference can always be satisfied.
- Approved leaves and other changes require management to regenerate the roster when an updated schedule is needed.
- Shifts are modeled as whole-day assignments; partial-day handovers and travel time are not modeled.
- Database persistence depends on the deployment storage configuration.
- Notifications and automated approval reminders are not implemented.
- Alternative roster-plan comparison is not implemented.

## Assignment Questions: Design Reasoning and Trade-offs

### 1. How did you model employees, brands, processes, pods, and their relationships?

I modeled employees, brands, processes, and pods as separate database entities using SQLAlchemy and SQLite. Their relationships are maintained through assignments, which connect employees to the brands and processes they handle. Assignments distinguish between primary and backup responsibilities.

Employee availability, leave information, and roster entries are maintained separately from organizational assignments. This keeps employee information, resource allocation, and monthly scheduling data organized independently.

This structure also allows managers to add or modify employees, brands, processes, pods, and assignments through the application without changing the underlying code.

### 2. How does your system generate a roster and determine whether it satisfies the required constraints?

The system uses Google OR-Tools CP-SAT to generate monthly rosters. It creates scheduling decision variables representing employee working days and process coverage.

The solver considers employee availability, approved leaves, assignments, workload capacity, staffing requirements, weekly offs, consecutive working days, and shift restrictions.

Hard constraints are enforced, while preferences such as preferred weekly-off days are optimized through penalty costs. A separate validation process checks the generated roster and manual changes.

The system prioritizes required coverage over employee preferences. If all requirements cannot be satisfied, uncovered requirements are reported for management review.

### 3. How did you handle the difference between single-resource brands and brands with multiple employees?

For single-owner brands, one employee is primarily responsible for all assigned processes. Backup employees can provide support when the primary employee is unavailable.

For shared brands, responsibilities can be distributed among multiple employees. They can handle different processes or share responsibility for the same process.

The assignment structure supports both arrangements without requiring separate scheduling systems for each type of brand.

### 4. What happens when an employee manages all processes for a brand but is unavailable on a required working day?

The system checks whether an assigned backup employee can cover the required processes. It considers availability and workload when identifying possible replacements.

If a suitable replacement is unavailable, the system reports the uncovered process requirements instead of silently assigning an unavailable employee or showing false coverage.

Management can then review backup assignments, change resource allocation, or regenerate the roster.

### 5. How does your system handle conflicting requirements or insufficient staffing?

The system prioritizes hard constraints such as approved leave, employee availability, workload capacity, weekly rest, and shift restrictions.

It checks whether the required staffing is available for the scheduled processes. When staffing is insufficient, uncovered requirements are reported for management review.

Soft preferences, such as preferred weekly-off days, can be relaxed to improve coverage. This approach prioritizes operational correctness over producing a roster that only appears complete.

### 6. Which parts of the process did you automate, and which did you leave under human control? Why?

I automated monthly roster generation, constraint checking, coverage validation, and backup recommendations.

The application provides management views for reviewing schedules:

- Company-wide view for the complete roster.
- Pod-wise view for employees under each pod lead.
- Brand-wise view for brand assignments and coverage.
- Process-wise view for process staffing.
- Employee-wise view for individual schedules.

Managers retain control over manual changes, reviewing unresolved conflicts, and approving rosters before publishing.

I chose this approach because scheduling rules can be handled by an optimization engine, but decisions involving insufficient staffing and operational exceptions should remain reviewable by people.

### 7. If the company doubled its team and brand count, what would you change about your solution?

I would migrate from SQLite to PostgreSQL for better support of concurrent users and larger datasets. I would move computationally expensive scheduling tasks to background jobs and improve database indexing and query performance.

I would also introduce authentication, role-based permissions, pagination, and more efficient validation to support a larger organization.

The existing separation between employees, brands, processes, pods, and assignments would help accommodate organizational growth.

### 8. If you had one additional week to work on this, what would you improve first?

I would first implement authentication and role-based access control, followed by persistent database storage and stronger automated testing.

After that, I would improve the approval workflow, cross-month weekly-off fairness, and alternative roster-plan comparison. I would also improve automatic roster regeneration after approved availability changes so managers do not have to manually initiate every update.

These improvements would make the application more reliable and suitable for practical organizational use.

## AI Assistance

AI assistance was used during development for coding support, debugging, test development, and documentation. The implementation and project decisions were reviewed during development.

## Author

**Tina Ram Pachpol**

Computer Engineering Undergraduate

- GitHub: https://github.com/tina17820-design
- LinkedIn: https://www.linkedin.com/in/tina-pachpol/
