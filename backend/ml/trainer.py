"""
Model trainer for SiteSense project delay and risk models.
"""
import os
import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from backend.ml.preprocessor import FEATURES, build_features_from_project, ProjectDataProcessor
from backend.ml.models import DelayModel, RiskClassifier
from backend.ml.confidence import ConfidenceEstimator


def _compute_synthetic_delay(p: dict) -> float:
    progress_gap = max(0.0, float(p.get("planned_progress", 0)) - float(p.get("actual_progress", 0)))
    total = max(1, p.get("total_workforce", 1))
    available = p.get("available_workforce", total)
    workforce_ratio = available / total
    weather_score = {"Good": 1.0, "Fair": 0.7, "Poor": 0.4}.get(p.get("weather_condition", "Fair"), 0.7)
    base_delay = progress_gap * 0.3
    equip = float(p.get("equipment_availability", 100))
    mat = float(p.get("material_availability", 100))
    resource_penalty = (
        (1.0 - workforce_ratio) * 5.0
        + (1.0 - equip / 100.0) * 3.0
        + (1.0 - mat / 100.0) * 3.0
    )
    weather_penalty = (1.0 - weather_score) * 4.0
    return max(0.0, base_delay + resource_penalty + weather_penalty)


class ProjectModelTrainer:
    MODEL_DIR = r"d:\SiteSense_R\models\saved"

    def __init__(self, model_dir=None):
        if model_dir:
            self.MODEL_DIR = model_dir
        os.makedirs(self.MODEL_DIR, exist_ok=True)

    def models_exist(self) -> bool:
        """Check if saved models exist."""
        return (
            os.path.exists(os.path.join(self.MODEL_DIR, "delay_model.pkl"))
            and os.path.exists(os.path.join(self.MODEL_DIR, "risk_classifier.pkl"))
            and os.path.exists(os.path.join(self.MODEL_DIR, "scaler.pkl"))
        )

    def train_and_save(self, projects_data: list) -> dict:
        """
        Builds training data from projects, augments if small, trains XGBoost models, saves them.
        Returns training metrics: {r2, mae, rmse, samples}
        """
        if not projects_data:
            # Fallback synthetic set
            from backend.seed_data import PROJECTS_DATA
            projects_data = PROJECTS_DATA

        # If data is small (< 50), generate slight synthetic jitter to ensure robust XGBoost training
        data_to_use = list(projects_data)
        if len(data_to_use) < 100:
            augmented = []
            for item in data_to_use:
                augmented.append(item)
                for _ in range(4):
                    jittered = dict(item)
                    jittered["planned_progress"] = float(np.clip(item["planned_progress"] + np.random.uniform(-5, 5), 0, 100))
                    jittered["actual_progress"] = float(np.clip(item["actual_progress"] + np.random.uniform(-5, 5), 0, 100))
                    jittered["equipment_availability"] = float(np.clip(item["equipment_availability"] + np.random.uniform(-8, 8), 20, 100))
                    jittered["material_availability"] = float(np.clip(item["material_availability"] + np.random.uniform(-8, 8), 20, 100))
                    augmented.append(jittered)
            data_to_use = augmented

        feature_rows = []
        delay_targets = []
        for p in data_to_use:
            f = build_features_from_project(p)
            feature_rows.append(f)
            delay = _compute_synthetic_delay(p)
            delay_targets.append(delay)

        df_X = pd.DataFrame(feature_rows)[FEATURES]
        y_delay = np.array(delay_targets)

        # Scale features
        processor = ProjectDataProcessor()
        X_scaled = processor.fit_transform(df_X)

        # Train/Test split
        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y_delay, test_size=0.2, random_state=42
        )

        # Train DelayModel
        delay_model = DelayModel()
        delay_model.train(X_train, y_train)
        metrics, preds = delay_model.evaluate(X_test, y_test)

        # Train RiskClassifier
        risk_classifier = RiskClassifier()
        risk_classifier.train(X_train, y_train)

        # Confidence Estimator
        conf_estimator = ConfidenceEstimator()
        y_train_preds = delay_model.predict(X_train)
        conf_estimator.fit(y_train, y_train_preds)

        # Save artifacts
        delay_model.save(os.path.join(self.MODEL_DIR, "delay_model.pkl"))
        risk_classifier.save(os.path.join(self.MODEL_DIR, "risk_classifier.pkl"))
        joblib.dump(processor.scaler, os.path.join(self.MODEL_DIR, "scaler.pkl"))
        joblib.dump(conf_estimator, os.path.join(self.MODEL_DIR, "confidence_estimator.pkl"))

        return {
            "r2": float(round(metrics["R2"], 4)),
            "mae": float(round(metrics["MAE"], 4)),
            "rmse": float(round(metrics["RMSE"], 4)),
            "samples": len(data_to_use),
            "message": "Models successfully trained and saved."
        }
