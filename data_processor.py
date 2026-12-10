import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

class DataProcessor:
    def __init__(self, file_path="construction_progress_dataset.csv"):
        self.file_path = file_path
        self.scaler = StandardScaler()
        self.features = [
            'day_number', 'workers_present', 'equipment_count', 
            'cement_used', 'steel_used', 'bricks_used', 
            'weather_factor', 'previous_progress'
        ]
        self.target = 'delay_days'
        
    def load_and_preprocess(self):
        """Loads data, scales features, and returns train-test splits."""
        df = pd.read_csv(self.file_path)
        
        # Ensure correct types and handle missing (though synthetic is likely clean)
        df = df.dropna()
        
        X = df[self.features]
        y = df[self.target]
        
        # Train-test split (80-20)
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42
        )
        
        # Fit scaler on train, transform train and test
        # Note: XGBoost is scale-invariant, but scaling helps if we try other models 
        # or for certain interpretations (like regularized components)
        X_train_scaled = pd.DataFrame(self.scaler.fit_transform(X_train), columns=self.features, index=X_train.index)
        X_test_scaled = pd.DataFrame(self.scaler.transform(X_test), columns=self.features, index=X_test.index)
        
        return X_train_scaled, X_test_scaled, y_train, y_test, X_train, X_test
    
    def transform_input(self, input_dict):
        """Transforms a single raw input dict into scaled dataframe for prediction."""
        df = pd.DataFrame([input_dict])
        df = df[self.features] # ensure order
        scaled_values = self.scaler.transform(df)
        return pd.DataFrame(scaled_values, columns=self.features)
