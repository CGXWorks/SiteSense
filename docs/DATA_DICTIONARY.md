# SiteSense Data Dictionary (Logical MVP & Milestone 2 Implemented Schema)

IDs are `Integer` autoincrement keys across Milestone 1.1–2 migrations (`backend/models_db.py`, `0002_milestone_1_1_foundation.py`, `0003_identity_auth.py`, `0004_admin_project_setup.py`, `0005_daily_reporting.py`); later analytics tables (`prediction_runs`, `simulation_runs`) remain logical design targets for Milestones 3–6. Monetary values use `Numeric(18, 2)` (`Decimal`) plus ISO 4217 currency code. Physical quantities store `Numeric(18, 4)` + `unit_code`.

> **Implementation Status (Milestone 2):** Implemented and migrated in `backend/models_db.py` (`0005_daily_reporting`): `organizations`, `users`, `project_assignments`, `working_calendars`, `projects`, `project_baselines`, `activities`, `activity_dependencies`, `activity_baseline_versions`, `audit_events`, `daily_reports`, `daily_activity_progress`, `workforce_observations`, `equipment_observations`, `material_observations`, `delay_events`, `expense_entries`, plus preserved legacy tables (`prediction_history`, `simulation_history`, `uploaded_datasets`, `imported_records`). Pending Milestones 4–6: `prediction_runs`, `simulation_runs`.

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

### daily_reports (Implemented M2 via `0005_daily_reporting`)
`id`, `project_id` (FK `projects.id`), `report_date` (`Date`, unique per `(project_id, report_date)`), `submitted_by_user_id` (FK `users.id`), `status` (`DRAFT` | `SUBMITTED` | `REVIEWED` | `RETURNED`), `version` (optimistic concurrency lock), `general_remarks`, `no_work_performed`, `no_work_reason`, `weather_condition`, `rainfall_mm` (`Numeric(8, 2)`), `weather_stoppage_hours` (`Numeric(6, 2)`), `submitted_at`, `reviewed_by_user_id` (FK `users.id`), `reviewed_at`, `review_note`, `created_at`, `updated_at`.

### daily_activity_progress (Implemented M2 via `0005_daily_reporting`)
`id`, `daily_report_id` (FK), `activity_id` (FK, unique per `(daily_report_id, activity_id)`), `completed_quantity_today` (`Numeric(18, 4)` >= 0), `unit_code_snapshot`, `work_hours` (`Numeric(6, 2)`), `remarks`, `created_at`, `updated_at`.

### workforce_observations (Implemented M2 via `0005_daily_reporting`)
`id`, `daily_report_id` (unique FK), `workers_present`, `skilled_workers_present`, `unskilled_workers_present`, `actual_work_hours` (`Numeric(8, 2)`), `overtime_hours` (`Numeric(8, 2)`), `remarks`. Validates `skilled + unskilled <= workers_present`.

### equipment_observations (Implemented M2 via `0005_daily_reporting`)
`id`, `daily_report_id` (FK), `equipment_type`, `required_count`, `available_count`, `operating_hours` (`Numeric(8, 2)`), `downtime_hours` (`Numeric(8, 2)`), `breakdown_count`, `remarks`. Validates `available_count <= required_count` and `operating_hours + downtime_hours <= 24`.

### material_observations (Implemented M2 via `0005_daily_reporting`)
`id`, `daily_report_id` (FK), `material_name`, `quantity_received` (`Numeric(18, 4)`), `quantity_consumed` (`Numeric(18, 4)`), `closing_stock` (`Numeric(18, 4)` nullable), `unit_code`, `availability_status` (`SUFFICIENT` | `LOW` | `SHORTAGE`), `remarks`.

### delay_events (Implemented M2 via `0005_daily_reporting`)
`id`, `daily_report_id` (FK), `activity_id` (optional FK), `category` (`WORKFORCE_SHORTAGE` | `EQUIPMENT_BREAKDOWN` | `MATERIAL_SHORTAGE` | `WEATHER` | `DESIGN_CHANGE` | `APPROVAL_DELAY` | `SITE_ACCESS` | `REWORK` | `OTHER`), `description`, `duration_hours` (`Numeric(6, 2)` > 0 and <= 24), `start_time`, `end_time`, `resolved`, `created_at`.

### expense_entries (Implemented M2 via `0005_daily_reporting`)
`id`, `daily_report_id` (FK), `activity_id` (optional FK), `expense_category` (`LABOUR` | `MATERIALS` | `EQUIPMENT` | `SUBCONTRACTOR` | `TRANSPORTATION` | `OTHER`), `description`, `amount` (`Numeric(18, 2)` > 0), `currency_code` (enforced to match project currency), `vendor_name`, `reference_number`, `expense_date` (matched to `report_date`), `created_at`.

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
