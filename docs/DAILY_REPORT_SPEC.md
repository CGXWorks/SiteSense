# Project Manager Daily Report Specification

## 1. Guiding principle
The Project Manager reports what happened today. SiteSense already knows the project, its baseline, activities, units and budget. Do not ask the manager to re-enter those values each day.

One Daily Report has a shared header, one or more Activity Progress rows, optional Resource/Issue observations and one or more Expense lines.

## 2. Daily Report header
| Field | Required? | Source / rule |
|---|---|---|
| project_id | Yes | Pre-filled from assigned project selection |
| report_date | Yes | Default current date in project timezone; allow permitted backdating with audit trail |
| submitted_by | Yes | Authenticated user, never manually typed |
| shift | Optional | Day/night/other if relevant |
| site conditions summary | Optional | Short free-text summary |
| report status | System | Draft, Submitted, Needs Correction, Approved |

## 3. Activity progress rows (repeatable)
| Field | Required? | Source / rule |
|---|---|---|
| activity_id | Yes | Select from the project's active activities |
| block/zone/floor | Conditional | Inherited from activity or selected if activity is not pre-segmented |
| planned work today | Read-only | Calculated from schedule/work plan; may be blank if no daily plan configured |
| work completed today | Yes when work occurred | Numeric quantity in the activity's configured unit |
| unit | Read-only | From activity definition (m³, m², tonnes, metres, units, etc.) |
| accepted/rejected quantity | Optional | Use if quality/inspection acceptance is tracked; accepted quantity drives verified progress |
| work hours | Optional | Actual duration the activity was worked |
| remarks | Conditional | Required when no work occurred, output is zero despite plan, or an issue is reported |

For activities that cannot be expressed as a simple physical quantity (e.g. approvals, mobilization), configure milestone/weighted completion input with a controlled status or percentage and supporting evidence. Do not force an arbitrary unit.

## 4. Workforce (daily shared summary or activity allocation)
MVP fields: workers present, productive labour hours, overtime hours and idle hours. Planned workforce can be shown read-only from the resource plan. Skilled/unskilled/trade-wise counts are optional extensions. If workforce is allocated per activity, store the allocation at activity-row level and avoid duplicating shared totals.

## 5. Equipment
Keep the MVP simple: equipment unavailable/downtime flag, downtime hours and reason; optional equipment type/count. Where practical, record available hours and operating hours and calculate utilization/availability. Do not ask the user to guess an availability percentage when actual operating/downtime data is available.

## 6. Materials
For key materials, optional line items can record material type, opening stock, delivered quantity, consumed quantity, closing stock and shortage indicator. Validate the stock equation where the business process supports it. For a simple first release, a “material issue today?” toggle plus category/remarks may be used, but it is less useful for forecasting than measured stock and delivery data.

## 7. Weather and interruptions
- Weather category: Clear, Cloudy, Rain, Extreme heat, High wind, Other/Unknown.
- Weather stoppage hours (optional numeric).
- Interruption/issue type: Workforce, Equipment, Material, Weather, Design/Approval, Safety, Quality/Rework, Access, Other.
- Lost hours or affected duration, description, resolution status.

Do not treat a weather category alone as proof that work was delayed; capture actual stoppage/impact when known.

## 8. Daily expenses
Repeatable line items:
- Category: Labour, Materials, Equipment, Subcontractor, Logistics/Transport, Permits/Fees, Other.
- Amount in the project's currency.
- Optional activity/cost code.
- Optional vendor/reference, description, paid/incurred status and receipt attachment.

The manager can select “No expenses recorded” only if policy permits. Expense totals are calculated by the system. Actual cost/expense is a monetary value, distinct from material quantity consumed.

## 9. Submission workflow
1. Project Manager opens an assigned project and chooses the report date.
2. SiteSense shows today's planned activities and previously submitted status.
3. Manager adds progress rows for completed/attempted activities.
4. Manager records workforce, equipment/material issues and interruptions only where applicable.
5. Manager enters expense lines or confirms no expenses.
6. System validates duplicate project/date submissions, activity quantities, units, dates and totals; supports draft save.
7. Manager submits. The report is immutable as a historical version; corrections create a revision/audit entry.
8. Admin can review/approve if approval is configured.
9. Progress, costs, schedule status and forecasts refresh from accepted/submitted records according to the chosen approval policy.

## 10. UI design guidance
Use a simple 3-step or single-page guided form:
A. Work completed (repeatable activity rows)
B. Site conditions and resources (mostly optional/conditional)
C. Expenses and notes

Use project defaults and activity units. Do not show model jargon, SHAP fields, planned progress calculations or CPM fields as inputs to the Manager. Show a concise submission summary before submit.

## 11. Implementation Status (Milestone 2)
- Implemented Alembic `0005_daily_reporting` tables (`daily_reports`, `daily_activity_progress`, `workforce_observations`, `equipment_observations`, `material_observations`, `delay_events`, `expense_entries`), domain validations (`backend/services/daily_report_service.py`), PM/Admin APIs (`backend/api/daily_reports.py`), and guided UI pages ([DailyReporting.jsx](file:///d:/SiteSense_R/frontend/src/pages/DailyReporting.jsx), [DailyReportHistory.jsx](file:///d:/SiteSense_R/frontend/src/pages/DailyReportHistory.jsx), [AdminDailyReports.jsx](file:///d:/SiteSense_R/frontend/src/pages/AdminDailyReports.jsx)).
- Cumulative progress percentages, earned value, and CPM delay forecasts remain excluded in Milestone 2 and are scheduled for Milestone 3.
