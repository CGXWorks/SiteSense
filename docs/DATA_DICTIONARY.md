# SiteSense Data Dictionary (Logical MVP)

This is a logical design, not a committed migration. IDs are UUIDs or stable generated IDs. Monetary values use Decimal plus currency code. Physical quantities always store a unit.

## Core tables

### users
`id`, `email`, `full_name`, `password_hash/provider_id`, `is_active`, `created_at`.

### organizations (optional for single-tenant MVP, recommended if SaaS)
`id`, `name`, `default_currency`, `created_at`.

### user_roles / project_assignments
Role is Admin or Project Manager (extensible). Project assignment links user to project and records assignment start/end and active status. Backend authorization must validate assignment on every project-scoped request.

### projects
`id`, `organization_id`, `project_code`, `name`, `project_type`, `location_text`, `timezone`, `currency_code`, `approved_budget_amount`, `planned_start_date`, `baseline_completion_date`, `lifecycle_status`, `working_calendar_id`, `created_by`, timestamps.

### project_baselines
`id`, `project_id`, `version`, `effective_from`, `approved_at`, `approved_by`, `reason`, `planned_start_date`, `planned_completion_date`, `budget_amount`, `currency_code`, `is_current`.

### activities
`id`, `project_id`, `parent_activity_id`, `activity_code`, `name`, `description`, `block_zone`, `floor_label`, `activity_type`, `tracking_method`, `planned_total_quantity`, `unit_code`, `budget_amount`, `baseline_start`, `baseline_finish`, `is_milestone`, `is_active`.

### activity_dependencies
`id`, `predecessor_activity_id`, `successor_activity_id`, `dependency_type` (initially Finish-to-Start; later other types), `lag_working_days`.

### activity_baseline_versions
`id`, `activity_id`, `project_baseline_id`, `planned_total_quantity`, `unit_code`, `baseline_start`, `baseline_finish`, `budget_amount`, `weight`.

### daily_reports
`id`, `project_id`, `report_date`, `submitted_by`, `status`, `summary`, `submitted_at`, `approved_by`, `approved_at`, `revision_number`, `supersedes_report_id`, timestamps.
Unique active submission rule should be enforced for project/date/shift or a clearly defined revision key.

### activity_progress_entries
`id`, `daily_report_id`, `activity_id`, `work_completed_quantity`, `accepted_quantity`, `rejected_quantity`, `unit_code`, `work_hours`, `remarks`.

### workforce_observations
`id`, `daily_report_id`, optional `activity_id`, `workers_present`, `skilled_workers`, `unskilled_workers`, `productive_hours`, `overtime_hours`, `idle_hours`.

### equipment_observations
`id`, `daily_report_id`, optional `activity_id`, `equipment_type`, `available_count`, `operating_hours`, `downtime_hours`, `downtime_reason`.

### material_observations
`id`, `daily_report_id`, optional `activity_id`, `material_type`, `opening_stock`, `delivered_quantity`, `consumed_quantity`, `closing_stock`, `unit_code`, `shortage_flag`, `expected_delivery_date`.

### issue_events
`id`, `daily_report_id`, optional `activity_id`, `category`, `description`, `lost_hours`, `started_at`, `ended_at`, `resolution_status`.

### expense_entries
`id`, `daily_report_id`, optional `activity_id`, `category`, `amount`, `currency_code`, `incurred_or_paid`, `vendor_reference`, `description`, `receipt_file_id`, `created_by`.

### prediction_runs
`id`, `project_id`, optional `activity_id`, `as_of_datetime`, `target_name`, `predicted_remaining_working_days`, `predicted_finish_date`, `forecast_project_finish_date`, `delay_days`, `day_convention`, `risk_level`, `model_version`, `dataset_version`, `baseline_version`, `feature_snapshot_json`, `explanation_json`, `uncertainty_json`.

### simulation_runs
`id`, `project_id`, optional `activity_id`, `created_by`, `baseline_prediction_id`, `scenario_inputs_json`, `assumptions_json`, `forecast_finish_date`, `delay_days`, `estimated_incremental_cost`, `created_at`.

### audit_events
`id`, `actor_id`, `entity_type`, `entity_id`, `action`, `before_json`, `after_json`, `created_at`.

## Data principles
- Do not store project manager name as free text only; link to a user account.
- Keep the project's approved budget distinct from actual expense entries and forecast final cost.
- Keep activity quantity and progress percent distinct from delay days.
- Project actual progress must be computed from activity values and documented activity weights, not a simple unweighted mean when activities differ in size/value.
- Avoid duplicating shared daily workforce totals at each activity unless allocation is genuinely known.
- Preserve original raw import rows and transformation provenance when importing historical CSVs.
