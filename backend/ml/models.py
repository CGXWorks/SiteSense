"""
ML models ported from root models.py.
XGBoost DelayModel + RiskClassifier — plotting code removed for API use.
"""
import numpy as np
import pandas as pd
import joblib
from xgboost import XGBRegressor, XGBClassifier
from sklearn.metrics import r2_score, mean_absolute_error, mean_squared_error, accuracy_score, f1_score


class DelayModel:
    def __init__(self):
        # Configured to prevent overfitting and generalize well to new data
        self.model = XGBRegressor(
            n_estimators=400,
            learning_rate=0.03,
            max_depth=5,
            subsample=0.8,
            colsample_bytree=0.8,
            reg_alpha=0.5,     # L1 regularization
            reg_lambda=1.5,    # L2 regularization
            gamma=0.1,         # Minimum loss reduction required to make a further partition
            random_state=42
        )

    def train(self, X_train, y_train):
        self.model.fit(X_train, y_train)

    def evaluate(self, X_test, y_test):
        preds = self.model.predict(X_test)
        r2 = r2_score(y_test, preds)
        mae = mean_absolute_error(y_test, preds)
        rmse = np.sqrt(mean_squared_error(y_test, preds))
        return {"R2": r2, "MAE": mae, "RMSE": rmse}, preds

    def predict(self, X):
        return self.model.predict(X)

    def save(self, path):
        joblib.dump(self.model, path)

    def load(self, path):
        self.model = joblib.load(path)
        return self


class RiskClassifier:
    def __init__(self):
        self.model = XGBClassifier(
            n_estimators=300,
            learning_rate=0.03,
            max_depth=4,
            subsample=0.8,
            colsample_bytree=0.8,
            reg_alpha=0.5,
            reg_lambda=1.5,
            random_state=42,
            eval_metric='mlogloss',
        )
        self.classes = ['LOW', 'MEDIUM', 'HIGH']

    def _create_risk_labels(self, y):
        """Thresholds: <1=LOW, 1-3=MEDIUM, >3=HIGH"""
        labels = np.zeros_like(y, dtype=int)
        labels[(y >= 1) & (y <= 3)] = 1
        labels[y > 3] = 2
        return labels

    def train(self, X_train, y_train_delay):
        y_train_class = self._create_risk_labels(y_train_delay)
        self.model.fit(X_train, y_train_class)

    def evaluate(self, X_test, y_test_delay):
        y_test_class = self._create_risk_labels(y_test_delay)
        preds = self.model.predict(X_test)
        acc = accuracy_score(y_test_class, preds)
        f1 = f1_score(y_test_class, preds, average='weighted')
        return {"Accuracy": acc, "F1-Score": f1}

    def predict_risk(self, X):
        pred_idx = self.model.predict(X)
        return [self.classes[int(p)] for p in pred_idx]

    def save(self, path):
        joblib.dump(self.model, path)

    def load(self, path):
        self.model = joblib.load(path)
        return self
