# SiteSense Data & Dataset Audit Report (Milestone 0)

**Audit Date:** December 10, 2026  
**Scope:** Strictly read-only inspection of all workspace CSV datasets, dataset generator scripts, and the live SQLite database (`d:\SiteSense_R\sitesense.db`).  
**Epistemic Standard:** Every count, dtype, range, correlation, and schema detail below was observed directly via Python read-only inspection scripts executed against the workspace files. Unknowns and inferences are explicitly marked.

---

## 1. Inspection Commands & Verification Summary

| Inspection Target | Method / Command Summary | Outcome |
|---|---|---|
| Workspace VCS & Root Listing | PowerShell `Test-Path .git`, `Get-ChildItem -Force` | Succeeded (`No .git repository in d:\SiteSense_R`) |
| 4 CSV Datasets + Root Copy | Python `pandas.read_csv`, `hashlib.sha256`, `duplicated()`, `agg(['min','max','mean','std'])`, `nunique()` | Succeeded across all 5 file paths |
| Delay Formula & Sequential Checks | Python `groupby(['block_id','floor_no'])`, `shift(-1)`, `np.corrcoef` | Succeeded (`corr = 0.999843`, exact ratio `1.200000` std `4.22e-15`) |
| Live SQLite Schema & Counts | Python `sqlite3.connect('file:d:/SiteSense_R/sitesense.db?mode=ro', uri=True)` + `PRAGMA table_info` + `COUNT(*)` | Succeeded (`5` tables inspected read-only) |

---

## 2. Dataset Inventory & Provenance Overview

| Dataset Path | SHA-256 Prefix | Rows | Cols | Grain / Record Unit | Origin / Provenance | Supports Genuine ML Training? |
|---|---|---|---|---|---|---|
| `data/construction_progress_dataset.csv` *(identical to root `construction_progress_dataset.csv`)* | `25d6ad5d855aac07` | 1,800 | 12 | Daily observation per `(block_id, floor_no, day_number)` across 15 block-floor units | **Synthetic** (deterministic linear `delay_days` formula; unknown external generator prior to Feb 16, 2026) | **No** — target is mathematically derived from `day_number` & `actual_progress`; only 15 synthetic units |
| `data/construction_progress_mapped.csv` | *(derived Nov 12, 2026)* | 1,800 | 11 | Synthetic project-shaped rows transformed 1:1 from `construction_progress_dataset.csv` | **Transformed Synthetic** (created Nov 12, 2026 via ad-hoc script in session) | **No** — turns 15 block-floor time series into 1,800 fake "projects" with synthesized workers/equipment/location/PM |
| `data/construction_large_scale_dataset.csv` | `2ef31d0209dd644c` | 3,200 | 11 | Independent synthetic project snapshots | **Synthetic** (generated Nov 12, 2026 by `data/generate_large_scale_dataset.py` with `seed=42`) | **No** — `Expected_Delay_Days` is a hardcoded formula + Gaussian noise; 2,353 colliding names across 3,200 rows |
| `data/sample_dataset.csv` | `0494bc1692dd9f65` | 10 | 11 | Synthetic project summary fixtures | **Synthetic** (hand-crafted demo CSV created Nov 11, 2026 for ingestion UI testing) | **No** — 10 synthetic demonstration rows only |

> **Critical Finding:** None of the four datasets in `d:\SiteSense_R` contain genuine, observed historical construction outcomes, real calendar dates, activity taxonomies, or financial/expense records.

---

## 3. Detailed Per-Dataset Analysis

### 3.1 `data/construction_progress_dataset.csv` (and Root `construction_progress_dataset.csv`)
- **Identity Verification:** Root `construction_progress_dataset.csv` (mtime `16-02-2026`) and `data/construction_progress_dataset.csv` (copied `12-11-2026`) have identical SHA-256 prefix `25d6ad5d855aac07`, shape `(1800, 12)`, and `157,225` bytes.
- **Shape & Quality:** `1,800` rows, `12` columns, `0` missing values, `0` exact duplicate rows.
- **Hierarchy / Unit Analysis:**
  - `block_id`: `3` unique values (`'A'`: 600, `'B'`: 600, `'C'`: 600).
  - `floor_no`: `5` unique integers (`1..5`).
  - `day_number`: `120` unique integers (`1..120`) for every `(block_id, floor_no)` pair (`3 × 5 × 120 = 1,800` rows).
  - **Key Uniqueness:** Composite `(block_id, floor_no, day_number)` uniquely identifies all 1,800 rows (`15` distinct block-floor time series, **NOT** 1,800 projects).
  - **Activities & Dates:** No activity column exists; no calendar dates exist (`day_number` is an abstract 1–120 day index).
- **Columns, Dtypes, Ranges & Units:**

| Column | Dtype | Nulls | Unique | Min | Max | Mean | Std | Units / Notes |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `block_id` | `object` | 0 | 3 | — | — | — | — | `'A'`, `'B'`, `'C'` |
| `floor_no` | `int64` | 0 | 5 | 1 | 5 | 3.00 | 1.41 | Floor number |
| `day_number` | `int64` | 0 | 120 | 1 | 120 | 60.50 | 34.65 | Relative day index (no calendar date or working/calendar convention) |
| `workers_present` | `int64` | 0 | 12 | 8 | 19 | 13.56 | 3.50 | Headcount |
| `equipment_count` | `int64` | 0 | 4 | 1 | 4 | 2.49 | 1.12 | Integer count (untyped equipment) |
| `cement_used` | `int64` | 0 | 1,629 | 5,009 | 14,996 | 9,950.30 | 2,882.41 | **Unlabeled units** (likely kg or grams; not specified) |
| `steel_used` | `int64` | 0 | 1,343 | 1,000 | 3,999 | 2,478.76 | 859.17 | **Unlabeled units** (likely kg; not specified) |
| `bricks_used` | `int64` | 0 | 1,542 | 3,001 | 8,996 | 5,913.80 | 1,712.18 | **Unlabeled units** (likely count; not specified) |
| `weather_factor` | `float64` | 0 | 2 | 0.85 | 1.00 | 0.97 | 0.06 | Binary-like multiplier (`1.0` or `0.85` only) |
| `previous_progress` | `float64` | 0 | 1,786 | 0.00 | 97.19 | 47.89 | 27.95 | Cumulative % (`0–100`) |
| `actual_progress` | `float64` | 0 | 1,800 | 0.58 | 98.00 | 48.70 | 27.95 | End-of-day cumulative % (`0–100`) |
| `delay_days` | `float64` | 0 | 1,753 | 0.00 | 5.74 | 2.06 | 1.22 | Synthetic delay days |

- **Sequential Continuity & Target Derivation (Verified):**
  - Within every `(block_id, floor_no)` series, `max |actual_progress(t) - previous_progress(t+1)| = 0.0`. Each row is day `t` of an unbroken cumulative sequence.
  - Testing `delay_days / (day_number * (100/120) - actual_progress)` across all `1,700` rows where `(day_number * 100/120 - actual_progress) > 0.1` yields **`mean = 1.200000`, `std = 4.22e-15`, `min = 1.200000`, `max = 1.200000`**.
  - Therefore, `delay_days` is an **exact algebraic formula**: `delay_days = max(0, day_number - 1.2 * actual_progress)` (assuming a fixed uniform 120-day baseline of `0.8333%/day`). It is **not** an observed project delay outcome.
- **Sample Rows:**
  ```text
  A,1,1,14,4,5860,2294,8226,1.0,0.0,0.7534795715630697,0.09582451412431645
  A,1,2,14,3,10578,3135,6444,1.0,0.7534795715630697,1.7295901337108437,0.0
  A,1,3,15,3,6685,1769,5391,0.85,1.7295901337108437,2.405007039449511,0.11399155266058666
  ```

---

### 3.2 `data/construction_progress_mapped.csv`
- **Shape & Quality:** `1,800` rows, `11` columns, `0` missing values, `0` exact duplicate rows, `1,800` unique `Project_Name` strings.
- **Provenance & Transformation Trace (Verified from Nov 12 session script):**
  Created on `12-11-2026 10:57` by transforming `construction_progress_dataset.csv` 1:1 into `sample_dataset.csv`'s column schema so it could upload cleanly into `DataIngestion.jsx`:
  - `Project_Name` = `f"Tower {block_id} - Floor {floor_no} (Day {day_number})"` (converts 15 daily time series into 1,800 distinct project names).
  - `Site_Location` & `Project_Manager` = deterministic lookup dictionaries keyed only by `block_id` (`A`->`Mumbai High-Tech Zone`/`Rajesh Sharma`, `B`->`Bengaluru Outer Ring Road`/`Ananya Sen`, `C`->`Hyderabad Financial District`/`Vikramaditya Roy`).
  - `Planned_Progress_Pct` = `round(min(100.0, max(actual_progress, actual_progress + delay_days * 0.8)), 2)` (`0.83`–`99.92`, mean `50.35`).
  - `Current_Progress_Pct` = `round(actual_progress, 2)` (`0.58`–`98.00`, mean `48.70`).
  - `Total_Workers` = `int(round(workers_present * 1.25))` (`10`–`24`, mean `16.91`); `Workers_Available` = `workers_present` (`8`–`19`).
  - `Equipment_Status_Pct` = `min(100.0, 45.0 + equipment_count * 12.5)` (`57.5`, `70.0`, `82.5`, `95.0` — only 4 distinct values).
  - `Materials_Status_Pct` = `clip(((cement/10000 + steel/2500 + bricks/6000) / 3) * 80, 50, 100)` (`50.0`–`100.0`, mean `78.83`).
  - `Weather` = `'Good'` (`>=0.95`, 1,427 rows) or `'Fair'` (`>=0.80`, 373 rows); zero `'Poor'` rows.
  - `Expected_Delay_Days` = `round(delay_days, 2)` (`0.00`–`5.74`, mean `2.06`).
- **Assessment:** Purely a schema-adapter demo artifact. Introduces synthetic/arbitrary scaling assumptions (`1.25x` workforce, `45 + 12.5*count` equipment %) and misrepresents daily floor logs as 1,800 projects.

---

### 3.3 `data/construction_large_scale_dataset.csv` (Generated by `data/generate_large_scale_dataset.py`)
- **Shape & Quality:** `3,200` rows, `11` columns, `0` missing values, `0` exact duplicate rows.
- **Provenance & Generation Formula (Verified directly in `data/generate_large_scale_dataset.py`):**
  Generated on `12-11-2026 10:57` using `random.seed(42)` and `np.random.seed(42)`.
  - Draws 70% "healthy", 20% "moderate bottleneck", and 10% "severe distress" profiles across 12 project templates, 18 Indian cities, and 16 manager names.
  - `Expected_Delay_Days = round(max(0.0, 0.38*max(0, progress_gap) + 0.06*w_loss + 0.05*eq_loss + 0.07*mat_loss + WEATHER_PENALTY + Normal(0, 0.35)), 1)`.
- **Key Uniqueness & Coverage Issues:**
  - `Project_Name` has only **`2,353` unique values** across `3,200` rows (`unit_id` only cycles `26 × 15 = 390` combinations per template, so names collide up to 4 times—e.g. `'Bayview Marina Resort Wing R2'` appears 4 times with unrelated cities/managers/progress).
  - Numeric ranges: `Planned_Progress_Pct` (`10.0–95.0`), `Current_Progress_Pct` (`2.0–96.3`), `Total_Workers` (`80–750`), `Workers_Available` (`42–725`), `Equipment_Status_Pct` (`45.0–98.0`), `Materials_Status_Pct` (`40.1–98.0`), `Weather` (`Good`: 2,149, `Fair`: 746, `Poor`: 305), `Expected_Delay_Days` (`0.2–20.1`, mean `5.05`, std `4.31`).
  - No project IDs, no dates, no activities, no units, no budgets/expenses.
- **Assessment:** Useful only for stress-testing bulk CSV upload performance; completely invalid for training/evaluating real-world predictive accuracy.

---

### 3.4 `data/sample_dataset.csv`
- **Shape & Quality:** `10` rows, `11` columns, `0` nulls, `0` duplicates, `10` unique `Project_Name` / `Site_Location` / `Project_Manager` values.
- **Columns & Ranges:** Matches `construction_large_scale_dataset.csv` schema:
  - `Planned_Progress_Pct`: `35.0–90.0` (mean `59.70`)
  - `Current_Progress_Pct`: `20.0–88.0` (mean `51.50`)
  - `Total_Workers`: `150–500` (mean `272.0`), `Workers_Available`: `130–390` (mean `235.0`)
  - `Equipment_Status_Pct`: `60.0–94.0` (mean `78.20`), `Materials_Status_Pct`: `55.0–95.0` (mean `75.70`)
  - `Weather`: `Good` (5), `Poor` (3), `Fair` (2)
  - `Expected_Delay_Days`: `0.5–7.8` (mean `3.49`)
- **Provenance:** Hand-crafted synthetic upload template (`11-11-2026`). Notice `sitesense.db` already contains 4 test uploads of this exact file (`40` rows in `imported_records`).

---

## 4. Existing SQLite Database Audit (`d:\SiteSense_R\sitesense.db`)

Inspected read-only on `2026-12-10` via SQLite `PRAGMA table_info` and row counts (ORM definitions in `backend/models_db.py`):

| Table | Row Count | Columns & Notes | Key Gaps vs. Target Architecture (`docs/DATA_DICTIONARY.md`) |
|---|---:|---|---|
| `projects` | 25 | `id`, `name`, `location`, `project_manager` (plain text), `planned_start` (`VARCHAR`), `planned_completion` (`VARCHAR`), `actual_progress`, `planned_progress`, `total_workforce`, `available_workforce`, `equipment_availability`, `material_availability`, `weather_condition`, `budget` (`FLOAT`), `status`, `risk_level`, `created_at`, `updated_at` | Mixes Admin setup, daily observations (`available_workforce`, `equipment/material_availability`, `weather_condition`), and derived outputs (`planned/actual_progress`, `risk_level`) in one flat row; no `currency_code`, no `organization_id`, no `user_id` FK, `FLOAT` budget instead of `Decimal`, no `project_baselines`, no `activities`. |
| `prediction_history` | 33 | `id`, `project_id` (FK), `predicted_delay_days`, `risk_category`, `confidence`, `shap_values_json`, `recommendations_json`, `created_at` | Missing `activity_id`, `as_of_datetime`, `model_version`, `dataset_version`, `baseline_version`, `day_convention`, and `feature_snapshot_json`. |
| `simulation_history` | 8 | `id`, `project_id` (FK), `original_delay`, `simulated_delay`, `original_risk`, `simulated_risk`, `simulation_params_json`, `created_at` | Missing `created_by`, `baseline_prediction_id`, `assumptions_json`, `forecast_finish_date`, `estimated_incremental_cost`. |
| `uploaded_datasets` | 4 | `id`, `filename`, `total_records`, `imported_records`, `rejected_records`, `status`, `created_at` | All 4 records are test uploads of `sample_dataset.csv`; lacks file SHA-256 checksum, raw blob/archive reference, and uploader user ID. |
| `imported_records` | 40 | `id`, `dataset_id` (FK), `project_name`, `location`, `planned_progress`, `actual_progress`, `workforce_total`, `workforce_available`, `equipment_availability`, `material_availability`, `weather_condition`, `delay_days`, `imported_at` | Completely isolated from `projects` and ML pipeline; no `unit_code`, no `date`, no `project_id` linkage. |

---

## 5. Data Leakage, Quality Issues & ML Training Sufficiency Assessment

### 5.1 Leakage & Circularity Issues Found
1. **Algebraic Target Identity (`construction_progress_dataset.csv`):** `delay_days` equals `max(0, day_number - 1.2 * actual_progress)` (`corr = 0.999843`). Including `actual_progress` and `day_number` (or `previous_progress` at `t`, which is within `~1%` of `actual_progress` and leaks end-of-day completion rate) allows models to reverse-engineer the synthetic formula rather than learn construction risk.
2. **Time-Series Leakage in Legacy `DataProcessor` (`data_processor.py`):** Performs random 80/20 `train_test_split` across the 1,800 daily rows, splitting adjacent days (`day t-1`, `day t`, `day t+1`) of the same `(block_id, floor_no)` into train and test sets.
3. **Current Active `ProjectModelTrainer` (`backend/ml/trainer.py`) Synthetic Circularity:** Ignores all CSV files and trains `XGBRegressor` / `XGBClassifier` on `25` seeded `Project` rows jittered 5x (`125` rows) whose target `y` is computed by `_compute_synthetic_delay()` (`0.3*gap + (1-wf)*5 + (1-eq/100)*3 + (1-mat/100)*3 + (1-w)*4`). Thus the `R² = 0.9931` / `MAE = 0.4101` metric observed during Nov 11 build only measures how closely XGBoost memorized an artificial linear formula on 125 synthetic points.

### 5.2 Data Sufficiency Verdict (Per `docs/ML_MODEL_PLAN.md` Gate)
- **Distinct real projects observed:** `0`
- **Distinct completed real activities observed:** `0`
- **Calendar-dated longitudinal daily observations:** `0` (only abstract `day_number 1..120` in `construction_progress_dataset.csv`, and single snapshot dates in `seed_data.py`)
- **Verdict:** **Current available data is INSUFFICIENT for genuine ML delay forecasting.** Per `docs/ML_MODEL_PLAN.md` and `AGENTS.md` Rule 5:
  - Do **not** present metrics trained on `construction_progress_dataset.csv`, `construction_large_scale_dataset.csv`, or jittered `seed_data.py` as real-world predictive accuracy.
  - **Required Path:** First deploy the Milestone 1–3 Admin project/activity baseline setup, daily reporting workflow, and deterministic productivity + Critical Path Method (CPM) baseline (`remaining_quantity / recent_productivity`). Collect genuine dated activity observations and completed activity actual finish dates before training/validating Milestone 4 ML models across project-grouped and temporal splits. *(A universal minimum project count is not invented here because required sample size depends on activity variance and feature dimensionality; instead, enforce an explicit sufficiency gate verifying non-zero distinct completed activities across multiple independent projects with documented actual finish dates before enabling ML promotion.)*
