# SiteSense ML Model Plan

## Prediction objectives
1. Primary: predict remaining activity duration in working days as of a historical snapshot.
2. Derived: forecast project completion by combining activity remaining-duration estimates with the schedule network/CPM engine.
3. Derived: project delay in working/calendar days relative to the currently approved baseline completion date.
4. Later: classify recorded delay-event categories using verified labelled event data.

## Candidate models
- Baseline 1: remaining quantity / recent productivity.
- Baseline 2: simple linear/regularized regression where appropriate.
- Random Forest Regressor.
- CatBoost Regressor.
- XGBoost Regressor.

Select by validation performance, stability, calibration/uncertainty and operational interpretability, not by algorithm popularity. Deep learning is not justified until data volume and longitudinal coverage are assessed.

## Candidate features
Activity type, project type, construction phase, planned and actual progress, remaining quantity, elapsed/remaining baseline duration, recent productivity trends, cumulative labour hours, workforce shortage, equipment operating/downtime hours, material stock/delivery indicators, weather stoppage hours, issue-event hours, predecessor state, float and historical activity/project characteristics.

## Snapshot construction
For every historical snapshot date, build features only from information available on or before that date. The target may use a future actual finish date to determine remaining duration, but future progress, final quantities, future expenses, eventual delay cause and actual finish must never appear as input features.

## Validation
- Split by project so the same project does not leak across train and test.
- Also evaluate temporal generalization: train on earlier periods and validate/test on later periods.
- Where dataset size allows, use grouped cross-validation by project.
- Report MAE, RMSE and median absolute error in working days; report interval coverage if prediction intervals are produced.
- For risk classification, report per-class precision/recall/F1, PR-AUC where imbalance warrants it, and probability calibration.
- Compare against the productivity baseline and a schedule-only baseline.
- Keep a final holdout of unseen projects untouched until model selection.

## Data sufficiency gate
Before ML training, verify number of distinct projects, activities, observation dates, completed activities, target quality and project diversity. Row count alone is not sufficient. If reliable actual finish outcomes are unavailable, build the ingestion/scheduling/productivity baseline first and collect field observations; do not fabricate labels.

## Model operations
Track run parameters, dataset/version hash, feature schema, code version, validation splits, metrics and artifact in MLflow. Version deployed model and record model/dataset/baseline version with each prediction.

## Explainability and uncertainty
SHAP describes the model's feature attribution, not causal proof. Add uncertainty intervals using a method validated on held-out data (e.g. quantile model/conformal approach) before presenting coverage claims. Do not reuse the current synthetic residual confidence score as a calibrated probability without evaluation.

## Qwen role
Qwen3-1.7B is a narrative assistant over permission-checked backend facts and model outputs. It must not calculate authoritative delay, expenditure, progress or forecast values. Prompt it with structured, source-labelled data and constrain the output to explanation, caveats and references to metrics supplied by the backend.
