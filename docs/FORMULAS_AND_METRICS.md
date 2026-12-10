# SiteSense Formulas and Metric Definitions

All formulas must be implemented in tested backend services, not independently recreated in frontend components. Every metric must disclose its unit and as-of date.

## 1. Activity physical progress
For a quantity-tracked activity:

`cumulative_accepted_quantity = sum(accepted quantities from included daily reports)`

`actual_activity_progress_pct = min(100, cumulative_accepted_quantity / planned_total_quantity * 100)`

Handle rework/rejected work explicitly; do not silently count rejected work as accepted progress. If progress can legitimately exceed original quantity due to approved scope change, update a versioned baseline/scope quantity rather than allowing arbitrary values.

## 2. Planned progress
Planned progress comes from the time-phased baseline/activity schedule as of the report date. It is not entered by the Project Manager. For quantity-based activities, the schedule can include time-phased planned quantities/curves. If no detailed time-phased plan exists, an interim linear interpolation between baseline start and finish may be used but must be labelled as an approximation.

## 3. Project-level progress
Do not average activity percentages equally. Use documented activity weights, preferably budgeted work-package value or another approved consistent weight:

`project_actual_progress = sum(activity_weight * activity_actual_pct) / sum(activity_weight)`

The same weighting basis and baseline version must be used for planned progress. Explain the chosen method in project configuration/reporting.

## 4. Productivity
`activity_productivity = accepted_quantity / productive_working_days` or a labour-productivity measure such as `accepted_quantity / actual_labour_hours`.

Use rolling windows (e.g. recent 7/14 working days) only when enough valid observations exist. Exclude non-working days and zero-production interruption days from denominators according to a documented rule; retain them separately as delay/idle events.

## 5. Remaining duration baseline
For quantity-based activities:
`remaining_quantity = max(0, planned_total_quantity - cumulative_accepted_quantity)`
`baseline_remaining_working_days = remaining_quantity / representative_recent_productivity`

If productivity is zero/insufficient, do not divide by zero or fabricate a forecast. Return “insufficient data” or use an approved engineering estimate with an explicit low-confidence/assumption label.

## 6. Delay in days
`activity_delay_days = forecast_activity_finish_date - current_baseline_activity_finish_date`
`project_delay_days = forecast_project_finish_date - current_approved_baseline_completion_date`

Compute using the configured day convention: working days according to the project calendar or calendar days. Display the convention, e.g. “8 working days late”. Never use physical quantity units for delay.

## 7. Critical Path Method
Use activity durations, project working calendar and dependency relationships to calculate earliest start/finish, latest start/finish, total float and critical path. Forecast activity durations replace or adjust remaining duration inputs; recalculate the network to obtain forecast project completion. For the first version, explicitly support and test Finish-to-Start dependencies; do not imply support for other relationship types until implemented.

## 8. Expenses and budget
`actual_expense_to_date = sum(valid expense entries)`
`remaining_approved_budget = approved_budget - actual_expense_to_date`
`cost_variance_forecast = estimate_at_completion - approved_budget`

The project currency is explicit. Do not sum different currencies without an exchange-rate policy and stored conversion metadata.

## 9. Earned Value Management (optional once activity budgets are configured)
- PV (Planned Value): budgeted value of work planned by status date.
- EV (Earned Value): budgeted value of accepted work completed by status date.
- AC (Actual Cost): actual costs incurred by status date.
- SPI = EV / PV (guard when PV = 0).
- CPI = EV / AC (guard when AC = 0).
- Simple EAC estimate = BAC / CPI (only when CPI is meaningful and assumptions are stated).

Do not calculate earned value from raw quantities across incompatible units without a consistent budgeted-value mapping.

## 10. What-if simulation
Use the current productivity baseline and estimate scenario productivity using response factors for workforce, equipment, material availability and working conditions. A possible form is:

`P_scenario = P_base * (W_s/W_base)^alpha * (E_s/E_base)^beta * M_factor * H_factor`

This is a hypothesis/model form, not a validated law. Alpha/beta and other factors must be estimated from suitable historical observations or clearly labelled as user-configurable assumptions. Include diminishing returns, crew/equipment capacity constraints, material constraints and schedule dependencies. Calculate added resource cost separately and recompute the schedule. Show baseline versus scenario finish date, delay days and incremental cost. Do not persist scenario values as actual progress.

## 11. Risk
Risk level is a derived rule/model output based on forecast delay, float, cost variance and issue signals. Document thresholds, expose the reason and allow an authorized audited override only if needed. Do not accept free-form user-entered risk as the source of truth.
