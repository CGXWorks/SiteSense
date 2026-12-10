"""
Model inference manager for SiteSense.
Loads trained models (DelayModel, RiskClassifier, Scaler, ConfidenceEstimator)
and provides fallback rule-based predictions when models are unavailable.
"""
import os
import joblib
import pandas as pd
from backend.ml.preprocessor import FEATURES, build_features_from_project, ProjectDataProcessor
from backend.ml.models import DelayModel, RiskClassifier
from backend.ml.recommender import ProjectRecommendationEngine
from backend.ml.shap_explainer import SHAPExplainer


class ProjectPredictor:
    def __init__(self):
        self.delay_model = None
        self.risk_classifier = None
        self.scaler = None
        self.conf_estimator = None
        self.recommender = ProjectRecommendationEngine()
        self.shap_explainer = SHAPExplainer()
        self.ready = False

    def load_models(self, model_dir=r"d:\SiteSense_R\models\saved"):
        try:
            delay_path = os.path.join(model_dir, "delay_model.pkl")
            risk_path = os.path.join(model_dir, "risk_classifier.pkl")
            scaler_path = os.path.join(model_dir, "scaler.pkl")
            conf_path = os.path.join(model_dir, "confidence_estimator.pkl")

            if os.path.exists(delay_path) and os.path.exists(risk_path) and os.path.exists(scaler_path):
                self.delay_model = DelayModel().load(delay_path)
                self.risk_classifier = RiskClassifier().load(risk_path)
                self.scaler = joblib.load(scaler_path)

                if os.path.exists(conf_path):
                    self.conf_estimator = joblib.load(conf_path)

                self.shap_explainer.setup(self.delay_model)
                self.ready = True
                print("Predictor: Models loaded successfully.")
            else:
                print("Predictor: Model files not found, running in rule-based fallback mode.")
                self.ready = False
        except Exception as e:
            print(f"Could not load models: {e}")
            self.ready = False

    def predict(self, project_dict: dict):
        """
        Returns:
            predicted_delay_days (float),
            risk_category (str),
            confidence (str),
            recommendations (list)
        """
        features = build_features_from_project(project_dict)

        if self.ready:
            try:
                df = pd.DataFrame([features])[FEATURES]
                scaled = self.scaler.transform(df)
                df_scaled = pd.DataFrame(scaled, columns=FEATURES)

                pred_delay = float(self.delay_model.predict(df_scaled)[0])
                pred_delay = max(0.0, round(pred_delay, 2))

                risk_preds = self.risk_classifier.predict_risk(df_scaled)
                risk_raw = risk_preds[0] if risk_preds else "MEDIUM"
                risk = risk_raw.capitalize() if risk_raw.isupper() else risk_raw

                confidence = "Medium"
                if self.conf_estimator:
                    confidence = self.conf_estimator.estimate(pred_delay)

                recs = self.recommender.generate_recommendations(project_dict, pred_delay)
                return pred_delay, risk, confidence, recs
            except Exception as e:
                print(f"Error during ML inference, falling back: {e}")

        # Rule-based fallback
        progress_gap = features['progress_gap']
        workforce_ratio = features['workforce_ratio']
        equip = features['equipment_availability']
        material = features['material_availability']
        weather_score = features['weather_score']

        delay = max(
            0.0,
            progress_gap * 0.3
            + (1.0 - workforce_ratio) * 5.0
            + (1.0 - equip / 100.0) * 3.0
            + (1.0 - material / 100.0) * 3.0
            + (1.0 - weather_score) * 4.0
        )
        delay = round(delay, 2)
        risk = "Low" if delay < 3.0 else ("Medium" if delay < 8.0 else "High")
        confidence = "Medium"

        recs = self.recommender.generate_recommendations(project_dict, delay)
        return delay, risk, confidence, recs

    def explain(self, project_dict: dict) -> dict:
        """Returns SHAP or heuristic explanation for project features."""
        features = build_features_from_project(project_dict)
        if self.ready:
            df = pd.DataFrame([features])[FEATURES]
            scaled = self.scaler.transform(df)
            df_scaled = pd.DataFrame(scaled, columns=FEATURES)
            return self.shap_explainer.explain(df_scaled)
        else:
            df = pd.DataFrame([features])[FEATURES]
            return self.shap_explainer.explain(df)
