# Admin Project Setup Form Specification

The supplied screenshot is best treated as an existing **project create/edit form**, not as the daily update form. Retain its useful fields but move time-varying observations to daily reports and derived values to read-only displays.

## Field-by-field decision

| Screenshot field | Decision | Owner / behavior |
|---|---|---|
| Project Name | Keep; required | Admin enters once; unique project code recommended |
| Location | Keep; required | Admin enters site location; optionally structured locality/address and timezone |
| Project Manager | Keep; required before Active | Admin assigns a user account, not just a free-text name |
| Budget ($) | Keep but redesign | Label “Approved Budget”; currency selector (default INR for India, configurable per project); store decimal amount + ISO currency code, never hard-code `$` |
| Planned Start | Keep; required | Admin sets baseline start date |
| Planned Completion | Keep; required | Admin sets baseline finish date; must be after start |
| Planned Progress (%) | Remove from editable form | Calculate from time-phased baseline schedule at selected “as-of” date |
| Actual Progress (%) | Remove from editable form | Calculate from accepted activity progress records and activity weights |
| Total Workforce | Move to resource plan | Optional planned/target workforce, possibly by activity/trade; not a daily measurement |
| Available Workforce | Move to daily report | Actual available/present workforce on that report date |
| Equipment Availability (%) | Move to daily report | Derive from operating/available hours or record equipment-specific downtime; avoid manually entering a percentage if detailed values exist |
| Material Availability (%) | Move to daily report | Prefer material-specific stock/required quantity and shortage; optional high-level status only for MVP |
| Weather Condition | Move to daily report | Date-specific; store category and optional measurements/interruption hours |
| Status | Keep as lifecycle field | Admin-controlled Planning/Active/On Hold/Completed/Cancelled; status changes audited |
| Risk Level | Remove from ordinary editable form | System-calculated from schedule/cost/issue indicators; optional Admin override must be permissioned and audited |

## Recommended Admin form layout

### Section A — Basic details
- Project name (required)
- Project code (system generated or Admin supplied)
- Project type (residential/commercial/industrial/infrastructure/other)
- Location/site address (required)
- Project Manager (required for activation)
- Client/owner and contractor (optional)
- Project timezone and working calendar

### Section B — Budget and dates
- Approved budget (required before project activation)
- Currency (required, project-level)
- Planned start date (required)
- Baseline planned completion date (required)
- Default workdays/week and work hours/day
- Contingency/reserve (optional, separate from approved execution budget)

### Section C — Scope and schedule
- Add work packages/activities
- For each: activity name, optional block/floor/zone, planned total quantity, unit, baseline start/finish, predecessor(s), activity budget or budget weight
- Option to import initial schedule from a spreadsheet; routine daily reporting must not require spreadsheet uploads

### Section D — Resource plan (optional initially)
- Planned workforce target (by activity/trade if available)
- Planned equipment types/counts
- Key material plan or procurement requirements

### Section E — Lifecycle
- Status
- Activation/approval controls
- Baseline version and change reason when schedule/budget is revised

## Validation
- Budget >= 0; currency must be a valid configured code.
- Completion date > start date.
- Activity dates must be coherent with project dates unless explicitly approved as exceptions.
- Project Manager must be an active user and project assignment must be recorded.
- Activity total quantity must be positive for quantity-based tracking.
- A project can be saved as Planning without a complete activity schedule; it cannot produce meaningful activity-based forecasts until a baseline schedule is configured.

## Implementation Status (Milestone 1.3)
- Implemented via [ProjectForm.jsx](file:///d:/SiteSense_R/frontend/src/components/ProjectForm.jsx) (4-step Admin Setup Wizard + Admin Edit Basic Details mode), [Projects.jsx](file:///d:/SiteSense_R/frontend/src/pages/Projects.jsx), [ProjectDetail.jsx](file:///d:/SiteSense_R/frontend/src/pages/ProjectDetail.jsx), and [ScheduleManagement.jsx](file:///d:/SiteSense_R/frontend/src/pages/ScheduleManagement.jsx), backed transactionally by `POST /api/projects/setup`, `GET/POST/PUT/DELETE /api/calendars`, `GET/POST /api/projects/{id}/baselines`, `GET/POST/PUT/DELETE /api/projects/{id}/activities`, and `GET/POST/DELETE /api/projects/{id}/dependencies`.
- Daily observation fields and calculated progress/risk outputs have been removed from Admin project setup forms and deferred to Milestones 2–5.
