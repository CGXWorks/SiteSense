"""
Confidence estimator ported from root confidence_estimator.py.
"""
import numpy as np
import pandas as pd


class ConfidenceEstimator:
    def __init__(self):
        self.bins = None
        self.bin_stds = {}
        self.global_p33 = 0
        self.global_p66 = 0

    def fit(self, y_true, y_pred):
        residuals = np.abs(np.array(y_true) - np.array(y_pred))

        df = pd.DataFrame({'pred': y_pred, 'res': residuals})
        df['bin'] = pd.qcut(df['pred'], q=5, labels=False, duplicates='drop')

        bin_stds = df.groupby('bin')['res'].std().to_dict()
        self.bin_stds = bin_stds

        self.bins = pd.qcut(df['pred'], q=5, retbins=True, duplicates='drop')[1]
        self.bins[0] = -np.inf
        self.bins[-1] = np.inf

        std_values = list(bin_stds.values())
        self.global_p33 = np.percentile(std_values, 33)
        self.global_p66 = np.percentile(std_values, 66)

    def estimate(self, predicted_delay: float) -> str:
        """Return 'High', 'Medium', or 'Low' confidence string."""
        if self.bins is None:
            return "Medium"

        bin_idx = np.digitize([predicted_delay], self.bins)[0] - 1
        if bin_idx < 0:
            bin_idx = 0
        if bin_idx >= len(self.bin_stds):
            bin_idx = len(self.bin_stds) - 1

        local_std = self.bin_stds.get(bin_idx, np.mean(list(self.bin_stds.values())))

        if local_std <= self.global_p33:
            return "High"
        elif local_std <= self.global_p66:
            return "Medium"
        else:
            return "Low"
