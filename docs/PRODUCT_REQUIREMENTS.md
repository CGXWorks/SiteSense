# Product Requirements — SiteSense

## 1. Product objective
Provide a simple operating system for construction project monitoring: project setup by Admin, daily site reporting by Project Manager, automatic progress/budget/schedule calculations, delay forecasting, explanations and scenario analysis.

## 2. Roles and permissions
### Admin
- Create, edit, archive and view multiple projects.
- Assign and reassign Project Managers.
- Set project currency, approved budget, start/completion baseline and project status.
- Configure work packages, activities, quantities, units, activity budgets, schedule dates and dependencies.
- Review, approve/reject or request correction to daily reports according to the organization's workflow.
- View cross-project dashboard, budget performance, forecasts, risk and reports.
- Approve revised budgets and baseline schedule changes; retain previous versions.

### Project Manager
- View only assigned projects.
- View project baseline, assigned activities, outstanding reports and previous daily submissions.
- Submit daily progress and resource/issue observations.
- Enter daily expense line items and attach supporting documents where enabled.
- View own project's progress, costs, risks, forecast and recommendations.
- Correct a submitted report only through a versioned correction/revision flow; no silent historical overwrite.

## 3. Project setup (Admin, primarily one-time)
Required: project name, location/site address or locality, assigned manager, currency, approved budget, planned start date, baseline planned completion date, project type/category, and at least one activity/work package or an explicit setup state that the schedule is pending.

Recommended: client/owner, contractor, project code, working calendar (weekends/holidays), default working hours/day, project timezone, scope summary, optional planned workforce and contact information.

The Admin defines the activity schedule: activity name/code, optional block/zone/floor, total quantity, unit, baseline start/finish, activity budget (or budget allocation method), predecessor activities and whether the activity is a milestone.

Fields that should not be freely entered as static project attributes:
- Planned progress: calculated from the approved baseline schedule as of the selected date.
- Actual progress: calculated from accepted daily quantities against activity total quantity and weights.
- Available workforce: daily observation, not static project data.
- Equipment availability: daily observation, not static project data.
- Material availability: daily observation, preferably by material/work package where necessary.
- Weather condition: dated site observation.
- Risk level: computed from schedule/cost/operational indicators, with manual override only as a separately audited Admin action if a business case exists.

Status is managed as a controlled project lifecycle (Planning, Active, On Hold, Completed, Cancelled/Archived). Completed status should require explicit authorized confirmation; do not infer completion solely from a percentage field.

## 4. Project Manager daily reporting
A report is created for a project and site date. It can contain multiple activity progress rows plus common site conditions and multiple expense lines. Requiredness should be conditional: the manager should not be forced to fill equipment or material detail when not applicable.

### Minimum required daily input
1. Report date (default today in project timezone).
2. Activity/work package selection.
3. Work completed today (quantity + unit already defined by the activity), or an approved progress-entry method for activities whose output cannot be quantified.
4. Workforce present or productive labour hours (at least one meaningful labour measure).
5. Daily expense total/line items, or an explicit “No expenses recorded today” confirmation if financial reporting is required.
6. Short confirmation/remarks when no work was performed or a material interruption occurred.

### Optional/conditional daily input
- Skilled/unskilled workers or trade-wise labour count.
- Planned workers versus actual workers.
- Worker hours, overtime and idle hours.
- Equipment used, available count, operating hours and downtime hours/reason.
- Material delivered, consumed, available stock and shortage flag by material type.
- Weather category plus measured rainfall/temperature where available and weather-stoppage hours.
- Delay/issue event category, start/end or affected hours, description and resolution state.
- Evidence attachments: site photographs, delivery slips, invoices, timesheets or inspection records.

### Daily expenses
Expense lines should have date, category, amount, currency (inherited from project unless multi-currency is explicitly supported), optional activity/cost code, vendor/reference, description and optional receipt attachment. Categories: Labour, Materials, Equipment, Subcontractor, Logistics/Transport, Permits/Fees, Other. Store whether the figure is incurred/accrued or paid if finance reporting needs that distinction. Do not count material consumption value and invoice expense twice.

## 5. Dashboard requirements
### Admin dashboard
- Project count by lifecycle status.
- Projects needing attention.
- Project-level planned/actual progress and forecast delay in days.
- Approved budget, actual expenditure, remaining budget and estimate at completion.
- Cross-project expense trend and category breakdown.
- Upcoming milestones, overdue activities, report submission status.
- Filters by project, manager, status, location and time period.

### Project Manager dashboard
- Assigned project summary.
- Daily report submission action/status.
- Activities due/overdue and today's planned work.
- Planned versus actual progress.
- Delay forecast (days) and main verified risk indicators.
- Budget/expenditure summary and recent expense history.
- Resource/issue alerts and recommendations.

## 6. Predictive requirements
- Primary ML target: remaining activity duration in working days as of a historical prediction snapshot.
- Project completion forecast: schedule-engine calculation using activity duration estimates and precedence constraints.
- Project delay: difference between forecast completion and current approved baseline completion, in the configured working/calendar day convention.
- Risk category: derived from forecast delay and operational thresholds; thresholds must be documented and configurable.
- Explainability: model feature contributions are not claims of causation.

## 7. Usability constraints
- Daily reporting should be usable on laptop and mobile.
- Use defaults from the project setup; avoid re-entering project name, currency, units, planned quantities or baseline dates every day.
- Show only fields relevant to selected activity and available resources.
- Save draft and show validation errors clearly.
- Allow multiple activity rows in one submission.
- Display physical progress in the activity's unit and delay in days. Never show m³/m²/tonnes as a delay unit.

## 8. MVP exclusions
Defer drone progress detection, BIM synchronization, advanced multi-agent AI, deep learning, GWO optimization and automated procurement until core daily data, schedule and model validation are dependable.
