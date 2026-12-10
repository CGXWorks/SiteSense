# Proposed SiteSense Architecture

## Architectural style
Use a modular monolith initially: one FastAPI deployment with clear domain modules. Do not introduce microservices before there is a demonstrated scaling or team-ownership need.

## Logical layers
1. React + TypeScript frontend: Admin and Project Manager experiences, typed API client, form validation and chart presentation.
2. FastAPI API layer: authentication, role/project access checks, request validation and response serialization.
3. Domain/service layer: project setup, baseline schedule, activity progress, daily reports, expenses, budget calculations, scheduling, predictions, simulations and AI explanations.
4. Persistence: PostgreSQL + SQLAlchemy 2 + Alembic migrations. Store raw uploads separately from normalized records. Keep immutable daily-report revisions and approved baseline versions.
5. Analytics/ML: offline dataset builder and experiment pipeline; online prediction service loads a versioned artifact. MLflow tracks runs and registered models.
6. Local language model: Qwen3-1.7B through Ollama or another supported runtime for text explanation from verified backend result payloads. Optional Qwen3-VL-2B for image interpretation; not required for MVP.

## Main domain modules
- identity_access: users, roles, organizations and project assignments.
- projects: project metadata, lifecycle and approved budget.
- schedules: baseline versions, calendars, activities, dependencies and milestones.
- daily_reporting: daily report header, activity progress rows and revisions.
- resources: workforce, equipment and materials observations.
- expenses: categorized monetary expense records, receipts and cost codes.
- progress_engine: cumulative accepted quantity, weighted project progress and productivity.
- scheduling_engine: CPM forward/backward pass, float and forecast completion.
- forecasting: deterministic baseline and ML remaining-duration forecasts.
- explainability: SHAP and structured explanation payloads.
- simulation: scenario inputs, productivity response assumptions, schedule/cost recomputation.
- assistant: permission-aware retrieval of project analytics and LLM narrative generation.
- ingestion: optional initial project/schedule/history import, not mandatory daily operation.

## Data flow
Admin setup -> approved baseline/schedule -> daily report -> validation and persistence -> progress/cost calculations -> schedule engine -> ML forecast (where supported) -> risk and explanations -> dashboards and Qwen narrative.

## Persistence principles
- Project currency is explicit (ISO 4217 code) and amounts use Decimal, not floating-point.
- Physical quantities have units; units are stored/validated per activity.
- Dates use project timezone for UI and UTC timestamps for audit events.
- Baseline schedule changes create versions; predictions record the baseline version they used.
- Daily reports and expense lines retain creator, timestamps, approval/revision status and audit metadata.
- Store raw imported files with checksums and provenance; normalized rows retain source references.

## Suggested deployment path
Local development first, then Docker Compose for API, frontend and PostgreSQL. Keep model runtime optional and independently configurable. No Kubernetes or microservices for the first product release.
