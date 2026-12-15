# SiteSense — Daily Reporting & Expense User Guide (Milestone 2)

## 1. Project Manager Workflow (`/daily-reports`)
Assigned Project Managers log concise daily updates directly against their configured projects and activities without uploading CSV/Excel files:

1. **Section A — Report Information:** Select an assigned project and reporting date (cannot be before project start date or after today's date in the project's configured timezone).
2. **Section B — Construction Progress:**
   - Either check **No construction work performed today** and enter a mandatory explanation, OR add one or more activity rows.
   - Enter only **Completed Quantity Today** in the activity's configured unit (`m3`, `m2`, `m`, `kg`, `tonnes`, `numbers`, `units`, `lots`). Cumulative progress percentages and schedule delays are not manually entered.
3. **Section C — Resources, Weather & Interruptions:**
   - Record Weather (`Clear`, `Cloudy`, `Rain`, `Extreme Heat`, `High Wind`, `Other`), optional rainfall (mm), and stoppage hours.
   - Optionally enter Workforce counts (`workers_present`, `skilled`, `unskilled`, hours), Equipment counts/hours/downtime, Material receipts/consumption/stock/availability (`SUFFICIENT`, `LOW`, `SHORTAGE`), and Site Interruptions (`delay_events` in hours, clearly distinct from predicted project delay).
4. **Section D — Daily Expenses:** Add itemized expenses (`LABOUR`, `MATERIALS`, `EQUIPMENT`, `SUBCONTRACTOR`, `TRANSPORTATION`, `OTHER`). Currency is locked automatically to the project's configured ISO currency, and the authoritative daily total is computed on the backend using `Decimal`.
5. **Save Draft or Submit:** Save as `DRAFT` to continue later or click **Submit Report** to send for Admin review (`SUBMITTED`).

---

## 2. Report History & Returned Reports (`/daily-reports/history`)
- Displays reporting dates, projects, reported activity counts, daily expense totals, submission status (`DRAFT`, `SUBMITTED`, `RETURNED`, `REVIEWED`), and Admin review comments.
- Reports in `DRAFT` or `RETURNED` status can be opened, edited, and resubmitted. `SUBMITTED` and `REVIEWED` reports are locked read-only.

---

## 3. Admin Daily Report Monitoring (`/admin/daily-reports`)
Administrators can inspect all daily reports across their organization:
- Filter by Project, Project Manager, Reporting Date, and Status.
- Open any report to review progress quantities, resources, interruptions, itemized expenses, and backend-computed totals.
- For `SUBMITTED` reports:
  - Click **Mark as Reviewed** (`REVIEWED`) with optional review comments, OR
  - Click **Return for Correction** (`RETURNED`) with a mandatory explanation so the Project Manager can update and resubmit.
- Admins never overwrite Project Manager site observations directly; every transition is audited in `audit_events`.
