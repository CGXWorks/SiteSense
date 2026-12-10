import numpy as np
import pandas as pd
from xgboost import XGBRegressor, XGBClassifier
from sklearn.metrics import r2_score, mean_absolute_error, mean_squared_error, accuracy_score, f1_score, confusion_matrix
import matplotlib.pyplot as plt
import seaborn as sns
import os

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
        
    def evaluate(self, X_test, y_test, plot_dir=None):
        preds = self.model.predict(X_test)
        r2 = r2_score(y_test, preds)
        mae = mean_absolute_error(y_test, preds)
        rmse = np.sqrt(mean_squared_error(y_test, preds))
        
        results = {"R2": r2, "MAE": mae, "RMSE": rmse}
        
        if plot_dir:
            os.makedirs(plot_dir, exist_ok=True)
            # Actual vs Predicted
            plt.figure(figsize=(8, 6))
            plt.scatter(y_test, preds, alpha=0.5, color='blue')
            plt.plot([y_test.min(), y_test.max()], [y_test.min(), y_test.max()], 'r--', lw=2)
            plt.title('Actual vs Predicted Delay')
            plt.xlabel('Actual Delay (Days)')
            plt.ylabel('Predicted Delay (Days)')
            plt.tight_layout()
            plt.savefig(os.path.join(plot_dir, 'actual_vs_predicted.png'))
            plt.close()
            
            # Feature Importance
            plt.figure(figsize=(10, 6))
            importances = pd.Series(self.model.feature_importances_, index=X_test.columns)
            importances.sort_values().plot(kind='barh', color='orange')
            plt.title('Feature Importance (XGBRegressor)')
            plt.tight_layout()
            plt.savefig(os.path.join(plot_dir, 'feature_importance.png'))
            plt.close()
            
        return results, preds
    
    def predict(self, X):
        return self.model.predict(X)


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
            use_label_encoder=False
        )
        self.classes = ['LOW', 'MEDIUM', 'HIGH']
        
    def _create_risk_labels(self, y):
        # 0: LOW (<1), 1: MEDIUM (1-3), 2: HIGH (>3)
        labels = np.zeros_like(y)
        labels[(y >= 1) & (y <= 3)] = 1
        labels[y > 3] = 2
        return labels

    def train(self, X_train, y_train_delay):
        y_train_class = self._create_risk_labels(y_train_delay)
        self.model.fit(X_train, y_train_class)
        
    def evaluate(self, X_test, y_test_delay, plot_dir=None):
        y_test_class = self._create_risk_labels(y_test_delay)
        preds = self.model.predict(X_test)
        
        acc = accuracy_score(y_test_class, preds)
        f1 = f1_score(y_test_class, preds, average='weighted')
        cm = confusion_matrix(y_test_class, preds)
        
        if plot_dir:
            os.makedirs(plot_dir, exist_ok=True)
            plt.figure(figsize=(6, 5))
            sns.heatmap(cm, annot=True, fmt='d', cmap='Blues', xticklabels=self.classes, yticklabels=self.classes)
            plt.title('Risk Classification Confusion Matrix')
            plt.xlabel('Predicted')
            plt.ylabel('Actual')
            plt.tight_layout()
            plt.savefig(os.path.join(plot_dir, 'confusion_matrix.png'))
            plt.close()
            
        return {"Accuracy": acc, "F1-Score": f1}
        
    def predict_risk(self, X):
        pred_idx = self.model.predict(X)
        return [self.classes[int(p)] for p in pred_idx]
