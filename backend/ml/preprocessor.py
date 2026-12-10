"""
Data preprocessor for project-level features.
Ported from root data_processor.py but adapted to project-level metrics.
"""
import pandas as pd
from sklearn.preprocessing import StandardScaler
from datetime import datetime

FEATURES = [
    'planned_progress',
    'actual_progress',
    'workforce_ratio',          # available_workforce / total_workforce
    'equipment_availability',   # 0-100
    'material_availability',    # 0-100
    'weather_score',            # 1.0/0.7/0.4
    'progress_gap',             # planned - actual (key feature)
    'project_duration_days',    # (planned_completion - planned_start).days
]

TARGET = 'delay_days'


def build_features_from_project(project_dict: dict) -> dict:
    """Build feature dict from a project data dict."""
    total = max(1, project_dict.get('total_workforce', 1))
    available = project_dict.get('available_workforce', total)
    workforce_ratio = available / total

    weather_score = {'Good': 1.0, 'Fair': 0.7, 'Poor': 0.4}.get(
        project_dict.get('weather_condition', 'Fair'), 0.7
    )

    planned_progress = float(project_dict.get('planned_progress', 0))
    actual_progress = float(project_dict.get('actual_progress', 0))
    progress_gap = planned_progress - actual_progress

    # Parse dates for duration
    try:
        start = datetime.strptime(str(project_dict['planned_start']), '%Y-%m-%d')
        end = datetime.strptime(str(project_dict['planned_completion']), '%Y-%m-%d')
        duration = max(1, (end - start).days)
    except Exception:
        duration = 365  # fallback

    return {
        'planned_progress': planned_progress,
        'actual_progress': actual_progress,
        'workforce_ratio': workforce_ratio,
        'equipment_availability': float(project_dict.get('equipment_availability', 100)),
        'material_availability': float(project_dict.get('material_availability', 100)),
        'weather_score': weather_score,
        'progress_gap': progress_gap,
        'project_duration_days': float(duration),
    }


class ProjectDataProcessor:
    """
    Wraps StandardScaler for project-level feature transforms.
    XGBoost is scale-invariant, but we maintain the scaler for compatibility.
    """

    def __init__(self):
        self.scaler = StandardScaler()
        self.features = FEATURES

    def fit_transform(self, X: pd.DataFrame) -> pd.DataFrame:
        scaled = self.scaler.fit_transform(X)
        return pd.DataFrame(scaled, columns=self.features, index=X.index)

    def transform(self, X: pd.DataFrame) -> pd.DataFrame:
        scaled = self.scaler.transform(X)
        return pd.DataFrame(scaled, columns=self.features, index=X.index)

    def transform_input(self, project_dict: dict) -> pd.DataFrame:
        """Transform a single project dict into a scaled DataFrame row."""
        features = build_features_from_project(project_dict)
        df = pd.DataFrame([features])[self.features]
        scaled = self.scaler.transform(df)
        return pd.DataFrame(scaled, columns=self.features)
