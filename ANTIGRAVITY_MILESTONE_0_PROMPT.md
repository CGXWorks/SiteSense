# Antigravity Prompt — Execute SiteSense Milestone 0

Act as the Senior Software Architect and Data Auditor for the existing SiteSense workspace.

First read `AGENTS.md`, `PROJECT_CONTEXT_SUMMARY.md` and every document under `docs/`. The screenshot supplied by the user is an existing Project Create/Edit form. Its fields must be separated as described in `docs/ADMIN_PROJECT_SETUP_SPEC.md`: stable project setup fields stay with Admin; available workforce, equipment/material availability and weather move to dated daily reports; planned/actual progress and risk become calculated/read-only outputs.

## Authorization
You are authorized to execute **Milestone 0 only**. This is an audit, requirements and migration-planning milestone. Do not begin Milestone 1 implementation. Do not modify application source code, delete/rename files, change database schemas, install packages, retrain models or overwrite user data.

## Tasks
1. Inspect the complete live repository and distinguish active application code from legacy prototype files.
2. Inspect the actual contents of:
   - `data/construction_progress_dataset.csv`
   - `data/construction_progress_mapped.csv`
   - `data/construction_large_scale_dataset.csv`
   - `data/sample_dataset.csv`
   If a path differs, locate the exact file and record the actual path. Do not substitute generated assumptions for inspection.
3. For each dataset report exact row/column counts, column names/types, missingness, duplicates, key uniqueness, date coverage, units/ranges, distinct project/block/floor/activity counts, provenance evidence and target-label reliability. Show sample rows with sensitive data redacted if any.
4. Determine whether `delay_days` is observed, derived from dates, rule-generated or unknown. Trace transformations between raw and mapped files. Identify data leakage risks and whether rows are daily observations or independent project records.
5. Inspect the current form, frontend pages, API schemas, ORM models, tests and ML pipeline. Produce a current-vs-target field mapping using `docs/ADMIN_PROJECT_SETUP_SPEC.md` and `docs/DAILY_REPORT_SPEC.md`.
6. Review how the existing data model could represent organization/user roles, project assignments, project baselines, activities/dependencies, daily reports, progress, resources, issues, expenses, predictions and simulations.
7. Define the migration path from SQLite/current tables to the proposed logical schema. Do not execute migrations in this milestone.
8. Review current APIs and frontend/backend mismatches. Identify which code can be reused and which should be replaced later.
9. Assess whether available data supports genuine ML training. Report distinct project counts and completed activities—not just row counts. Recommend an explicit data-collection period or minimum data sufficiency gate; do not invent a universal minimum if the evidence does not support one.
10. Produce a dependency-ordered implementation plan for Milestones 1–8 and list risks, unresolved decisions and tests required.

## Required output files
Create/update only these documentation files:
- `docs/DATA_AUDIT_REPORT.md`
- `docs/FEATURE_GAP_ANALYSIS.md`
- `docs/TECHNICAL_DECISIONS.md`
- `docs/MILESTONE_0_REPORT.md`
- `PROJECT_CONTEXT_SUMMARY.md` (reflect observed facts and clearly mark unverified items)

Do not change the other application files. If documentation files already exist, preserve useful content and update them rather than blindly overwriting.

## Report standards
- Cite exact repository file paths and function/class names as evidence.
- Separate verified facts, inference, unknowns and recommendations.
- No fabricated model metrics, dataset provenance, actual project results or test results.
- State exactly which inspection commands were run and whether they succeeded.
- If a file is missing or unreadable, say so; do not guess its content.
- Finish with a recommended first Milestone 1 task and its files, API/database impact, acceptance tests and rollback considerations.

Stop after Milestone 0 and summarize the findings. Await explicit user authorization before implementation.
