# SiteSense — Admin Project Setup & Schedule User Guide (Milestone 1.3)

## 1. Prerequisites & Initial Admin Bootstrap
Before signing in as an Administrator on a fresh or existing pre-M1.3 database:
1. Ensure database migrations are at `head`:
   ```powershell
   python -m alembic upgrade head
   ```
2. Bootstrap the initial Organization and Admin account interactively (never hardcode credentials):
   ```powershell
   python -m backend.bootstrap_admin --interactive
   ```
3. Start backend & frontend:
   ```powershell
   uvicorn backend.main:app --reload
   # In a separate terminal:
   cd frontend; npm run dev
   ```

---

## 2. Managing Working Calendars (`/schedule`)
- Navigate to **Schedule Management** in the Admin sidebar.
- A default 6-day working calendar (`Monday–Saturday`, `8.00 hrs/day`) is automatically available per organization.
- Click **New Calendar** to customize:
  - Calendar name and IANA timezone (e.g. `Asia/Kolkata`).
  - Working weekdays toggle buttons (`Mon–Sun`).
  - Daily working hours (`> 0` and `<= 24`).
  - Site/public holiday dates (`YYYY-MM-DD`, duplicates prevented).

---

## 3. Creating a Construction Project (`Projects -> New Project`)
The 4-step Admin Setup Wizard guarantees atomic project creation (project + initial Baseline v1 + activities + dependencies + optional PM assignment):

1. **Step 1 — Project Details:** Enter Project Name, organization-unique Project Code, Construction Type, Site Location, Currency (`INR`, `USD`, `EUR`, `GBP`, `AED`, `SGD`, `AUD`, `CAD`, `JPY`), Approved Budget, Planned Start & Completion dates, Working Calendar, and Lifecycle Status (`Planning` draft vs. `Active`).
2. **Step 2 — Activities & Schedule:** Add multiple Blocks, Floors, and Zones inside one project; assign each activity a code, category, planned quantity, physical unit (`m3`, `m2`, `m`, `kg`, `tonnes`, `numbers`, `units`, `lots`), start/finish dates, optional activity budget, and Finish-to-Start (`FS`) predecessors. The live Budget Allocation Bar enforces `Allocated <= Approved`.
3. **Step 3 — Project Manager:** Select an eligible active Project Manager from your organization. Draft projects in `Planning` may remain unassigned initially; `Active` projects require an assigned manager.
4. **Step 4 — Review & Create:** Verify details, budget breakdown, and any date contradiction warnings, then click **Confirm & Create Project**.

---

## 4. Revising Baselines, Activities & Dependencies (`/projects/:id`)
Open any project from the **Projects** table:
- **Activities Tab:** Add or remove construction activities without touching other project blocks; activity budget sums remain validated against the approved project budget.
- **Dependencies Tab:** Link Finish-to-Start predecessors/successors. Self-dependencies, duplicates, cross-project links, and circular dependencies (`A -> B -> A`) are blocked cleanly. If a successor starts before its predecessor finishes, SiteSense surfaces a schedule warning and allows recording an optional override reason.
- **Baseline History Tab:** Click **New Baseline Revision** (or **Revise Baseline**) to approve updated dates, calendar, or budget. A revision reason is mandatory, existing versions (`v1`, `v2`, ...) are preserved immutably, and new forecasts store the baseline context.

---

## 5. Project Manager Experience
When signed in as a **Project Manager**:
- Only assigned projects appear under **My Projects**.
- Opening a project shows its approved baseline, working calendar, activities, dependencies, and budget allocation read-only.
- Admin-only creation, editing, budget changes, baseline revisions, and assignment controls are hidden on the UI and blocked (`403`) by the backend API.
