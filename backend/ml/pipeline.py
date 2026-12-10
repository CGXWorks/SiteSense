"""
SiteSense ML Pipeline integration.
Ported from root sitesense_pipeline.py and adapted for project-level predictions.
"""
from backend.ml.preprocessor import build_features_from_project


class SiteSensePipeline:
    def __init__(self, data_processor, delay_model, risk_classifier, recommendation_engine, confidence_estimator):
        self.processor = data_processor
        self.delay_model = delay_model
        self.risk_classifier = risk_classifier
        self.recommender = recommendation_engine
        self.conf_estimator = confidence_estimator

    def predict_project(self, project_dict: dict):
        """Runs the complete inference pipeline on a project dictionary."""
        scaled_input = self.processor.transform_input(project_dict)
        predicted_delay = float(self.delay_model.predict(scaled_input)[0])
        predicted_delay = max(0.0, predicted_delay)
        predicted_risk = self.risk_classifier.predict_risk(scaled_input)[0]

        recommendations = self.recommender.generate_recommendations(project_dict, predicted_delay)
        confidence = self.conf_estimator.estimate(predicted_delay)

        return {
            "predicted_delay_days": round(predicted_delay, 2),
            "risk_category": predicted_risk.capitalize() if predicted_risk in ['LOW', 'MEDIUM', 'HIGH'] else predicted_risk,
            "confidence": confidence,
            "recommendations": recommendations,
        }
