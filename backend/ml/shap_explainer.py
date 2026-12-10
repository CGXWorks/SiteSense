"""
SHAP explanation wrapper for SiteSense delay predictions.
"""
import numpy as np
import pandas as pd

SHAP_AVAILABLE = False
try:
    import shap
    SHAP_AVAILABLE = True
except ImportError:
    pass


class SHAPExplainer:
    def __init__(self):
        self.explainer = None
        self.available = SHAP_AVAILABLE

    def setup(self, model, X_train=None):
        if not self.available:
            return
        try:
            # XGBRegressor has .get_booster() or pass model.model directly
            target_model = getattr(model, "model", model)
            self.explainer = shap.TreeExplainer(target_model)
        except Exception as e:
            print(f"SHAP setup warning: {e}")
            self.explainer = None

    def explain(self, features_df: pd.DataFrame) -> dict:
        """Returns explanation dict containing feature_importance and per-feature contributions."""
        default_importance = {
            "progress_gap": 0.35,
            "workforce_ratio": 0.20,
            "equipment_availability": 0.15,
            "material_availability": 0.12,
            "weather_score": 0.10,
            "planned_progress": 0.04,
            "actual_progress": 0.03,
            "project_duration_days": 0.01,
        }

        if not self.available or self.explainer is None:
            return {
                "available": False,
                "message": "SHAP explainer using rule-based baseline.",
                "feature_importance": default_importance,
                "contributions": [
                    {"feature": k, "value": float(features_df[k].iloc[0]) if k in features_df.columns else 0.0, "impact": v}
                    for k, v in default_importance.items()
                ]
            }

        try:
            shap_vals = self.explainer.shap_values(features_df)
            if isinstance(shap_vals, list):
                shap_vals = shap_vals[0]
            if len(shap_vals.shape) > 1:
                vals = shap_vals[0]
            else:
                vals = shap_vals

            cols = list(features_df.columns)
            contributions = []
            importance_map = {}
            total_abs = float(np.sum(np.abs(vals))) or 1.0

            for col, v in zip(cols, vals):
                val_float = float(features_df[col].iloc[0]) if col in features_df.columns else 0.0
                impact_float = float(round(v, 4))
                contributions.append({
                    "feature": col,
                    "value": round(val_float, 2),
                    "impact": impact_float
                })
                importance_map[col] = float(round(abs(v) / total_abs, 4))

            # Sort contributions by absolute impact
            contributions.sort(key=lambda x: abs(x["impact"]), reverse=True)

            return {
                "available": True,
                "message": "SHAP TreeExplainer calculation successful.",
                "feature_importance": importance_map,
                "contributions": contributions
            }
        except Exception as e:
            return {
                "available": False,
                "message": str(e),
                "feature_importance": default_importance,
                "contributions": []
            }
