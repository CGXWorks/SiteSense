import numpy as np
import pandas as pd

class ConfidenceEstimator:
    def __init__(self):
        self.bins = None
        self.bin_stds = {}
        self.global_p33 = 0
        self.global_p66 = 0
        
    def fit(self, y_true, y_pred):
        
        residuals = np.abs(y_true - y_pred)
        
        # Determine the boundaries for 'Low', 'Medium', 'High' historical variance
        # We will use the standard deviations of residuals as our true variance metric
        
        # Create 5 bins based on predicted values (e.g., very fast, fast, normal, delayed, very delayed)
        df = pd.DataFrame({'pred': y_pred, 'res': residuals})
        df['bin'] = pd.qcut(df['pred'], q=5, labels=False, duplicates='drop')
        
        # Calculate standard deviation of residuals for each bin
        bin_stds = df.groupby('bin')['res'].std().to_dict()
        self.bin_stds = bin_stds
        
        # Save bins to map new predictions
        self.bins = pd.qcut(df['pred'], q=5, retbins=True, duplicates='drop')[1]
        self.bins[0] = -np.inf # Catch all lower
        self.bins[-1] = np.inf # Catch all higher
        
        # Define what constitutes high vs low variance based on the bin stds
        std_values = list(bin_stds.values())
        self.global_p33 = np.percentile(std_values, 33)
        self.global_p66 = np.percentile(std_values, 66)
        
    def estimate(self, predicted_delay):
        """
        Matches a new prediction to its historical bin and evaluates confidence 
        based on the localized variance of errors for that specific magnitude.
        """
        if self.bins is None:
            return "Medium"
            
        # Find which bin this prediction belongs to
        bin_idx = np.digitize([predicted_delay], self.bins)[0] - 1
        
        # Handle edge case where digitize maps out of bounds
        if bin_idx < 0: bin_idx = 0
        if bin_idx >= len(self.bin_stds): bin_idx = len(self.bin_stds) - 1
            
        # Get the historical variance (std of residuals) for predictions of this size
        local_std = self.bin_stds.get(bin_idx, np.mean(list(self.bin_stds.values())))
        
        # Lower error variance = Higher confidence
        if local_std <= self.global_p33:
            return "High"
        elif local_std <= self.global_p66:
            return "Medium"
        else:
            return "Low"
