# SiteSense Data Dictionary (Logical MVP & Milestone 1.3 Implemented Schema)

IDs are `Integer` autoincrement keys across Milestone 1.1–1.3 migrations (`backend/models_db.py`, `0002_milestone_1_1_foundation.py`, `0003_identity_auth.py`, `0004_admin_project_setup.py`); later tables (`daily_reports`, `expense_entries`, `prediction_runs`, etc.) remain logical design targets for Milestones 2–6. Monetary values use `Numeric(18, 2)` (`Decimal`) plus ISO 4217 currency code. Physical quantities store `Numeric(18, 4)` + `unit_code`.

> **Implementation Status (Milestone 1.3):** Implemented and migrated in `backend/models_db.py` (`0004_admin_project_setup`): `organizations`, `users`, `project_assignments`, `working_calendars`, `projects` (extended with `description`, `site_address`, `reference_number`, org-scoped unique `uq_org_project_code`), `project_baselines` (`working_calendar_id`, `approval_status`), `activities` (`zone_label`, `sort_order`, `status`), `activity_dependencies` (`override_reason`), `activity_baseline_versions`, `audit_events`, plus preserved legacy tables (`prediction_history` extended with `project_baseline_id`, `simulation_history`, `uploaded_datasets`, `imported_records`). Pending Milestones 2–6: `daily_reports`, `activity_progress_entries`, `workforce_observations`, `equipment_observations`, `material_observations`, `issue_events`, `expense_entries`, `prediction_runs`, `simulation_runs`.

## Core tables

### users (Implemented M1.1; Auth extended M1.2 via `0003_identity_auth`)
`id`, `organization_id` (FK `organizations.id`), `email` (globally unique normalized lowercase `String(254)`), `full_name`, `password_hash` (`String(255)` Argon2id digest added in M1.2), `role` (`ADMIN` | `PROJECT_MANAGER`), `is_active`, `created_at`, `updated_at`.

### organizations (Implemented M1.1)
`id`, `name`, `slug` (unique), `default_currency` (`INR`), `default_timezone` (`Asia/Kolkata`), `is_active`, `created_at`, `updated_at`.

### project_assignments (Implemented M1.1; Enforced M1.2)
Role is `ADMIN`, `PROJECT_MANAGER`, or `VIEWER`. Links `project_id` and `user_id` (unique per `(project_id, user_id, assignment_role)`) with `assigned_at`, `ended_at`, `is_active`, `created_at`, `updated_at`. Enforced on every backend project, prediction, simulation, insight, and SHAP endpoint via `verify_project_access()`.

### working_calendars (Implemented M1.1)
`id`, `organization_id` (FK), `name`, `timezone`, `workdays_per_week` (`1..7`), `work_hours_per_day` (`Numeric(5, 2)`), `weekend_days_json`, `holidays_json`, `is_default`, `created_at`, `updated_at`.

### projects (Implemented M1.1; Extended M1.3 via `0004_admin_project_setup`)
- **M1.1 & M1.3 Domain Columns:** `id`, `organization_id` (FK), `working_calendar_id` (FK), `created_by` (FK `users.id`), `project_code` (unique within organization via `uq_org_project_code`), `name`, `project_type`, `location`, `description`, `site_address`, `reference_number`, `timezone`, `currency_code` (`INR`), `approved_budget_amount` (`Numeric(18, 2)`), `planned_start`, `planned_completion`, `lifecycle_status`, `created_at`, `updated_at`.
- **Retained Legacy Columns (kept until old APIs/UI migrate):** `project_manager` (string), `actual_progress`, `planned_progress`, `total_workforce`, `available_workforce`, `equipment_availability`, `material_availability`, `weather_condition`, `budget` (`Float`), `status`, `risk_level`.

### project_baselines (Implemented M1.1; Extended M1.3 via `0004_admin_project_setup`)
`id`, `project_id` (FK), `working_calendar_id` (FK `working_calendars.id`), `version` (unique per project), `effective_from`, `approved_at`, `approved_by` (FK `users.id`), `approval_status` (`APPROVED`), `reason`, `planned_start_date`, `planned_completion_date`, `budget_amount` (`Numeric(18, 2)`), `currency_code`, `is_current`, `created_at`, `updated_at`.

### activities (Implemented M1.1; Extended M1.3 via `0004_admin_project_setup`)
`id`, `project_id` (FK), `parent_activity_id` (self FK), `activity_code` (unique per project), `name`, `description`, `block_zone`, `floor_label`, `zone_label`, `activity_type`, `tracking_method`, `planned_total_quantity` (`Numeric(18, 4)`), `unit_code` (`m3|m2|m|kg|tonnes|numbers|units|lots`), `budget_amount` (`Numeric(18, 2)` nullable), `currency_code`, `baseline_start`, `baseline_finish`, `sort_order`, `status`, `is_milestone`, `is_active`, `created_at`, `updated_at`.

### activity_dependencies (Implemented M1.1; Extended M1.3 via `0004_admin_project_setup`)
`id`, `project_id` (FK), `predecessor_activity_id` (FK), `successor_activity_id` (FK), `dependency_type` (CheckConstraint `'FS'` only initially), `lag_working_days`, `override_reason`, `created_at`, `updated_at`. Circular dependencies and cross-project edges prevented by `backend/services/dependency_validation.py`.

### activity_baseline_versions (Implemented M1.1)
`id`, `activity_id` (FK), `project_baseline_id` (FK), `planned_total_quantity` (`Numeric(18, 4)`), `unit_code`, `baseline_start`, `baseline_finish`, `budget_amount` (`Numeric(18, 2)` nullable), `weight` (`Numeric(8, 4)`), `created_at`, `updated_at`.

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

### audit_events (Implemented M1.1)
`id`, `actor_id` (FK `users.id`), `entity_type`, `entity_id`, `action`, `before_json`, `after_json`, `created_at`.

### Preserved Legacy Tables (`prediction_history`, `simulation_history`, `uploaded_datasets`, `imported_records`)
Retained intact in `backend/models_db.py` (`0001_baseline`) so existing prediction logs, simulations, and dataset imports remain operational until superseded in Milestones 2–6.

## Data principles
- Do not store project manager name as free text only; link to a user account.
- Keep the project's approved budget distinct from actual expense entries and forecast final cost.
- Keep activity quantity and progress percent distinct from delay days.
- Project actual progress must be computed from activity values and documented activity weights, not a simple unweighted mean when activities differ in size/value.
- Avoid duplicating shared daily workforce totals at each activity unless allocation is genuinely known.
- Preserve original raw import rows and transformation provenance when importing historical CSVs.
