import os
import pandas as pd
from data_processor import DataProcessor
from models import DelayModel, RiskClassifier
from recommendation_engine import RecommendationEngine
from confidence_estimator import ConfidenceEstimator
from sitesense_pipeline import SiteSensePipeline

def main():
    print("Loading and Preprocessing Data...")
    processor = DataProcessor(file_path="construction_progress_dataset.csv")
    X_train_scaled, X_test_scaled, y_train, y_test, X_train, X_test = processor.load_and_preprocess()
    
    print("Training Delay Prediction Model...")
    delay_model = DelayModel()
    delay_model.train(X_train_scaled, y_train)
    
    plot_dir = os.path.join(os.getcwd(), 'plots')
    
    print("Evaluating Delay Model...")
    regression_results, reg_preds = delay_model.evaluate(X_test_scaled, y_test, plot_dir=plot_dir)
    print(f"Regression Results: {regression_results}")
    
    if regression_results['R2'] < 0.8:
        print("Warning: R2 score is below target 0.80. Consider hyperparameter tuning.")
    
    print("Training Risk Classification Model...")
    risk_classifier = RiskClassifier()
    risk_classifier.train(X_train_scaled, y_train)
    
    print("Evaluating Risk Classifier...")
    classification_results = risk_classifier.evaluate(X_test_scaled, y_test, plot_dir=plot_dir)
    print(f"Classification Results: {classification_results}")
    
    print("Initializing Recommendation Engine and Confidence Estimator...")
    recommender = RecommendationEngine(delay_model, processor)
    
    conf_estimator = ConfidenceEstimator()
    # Fit confidence estimator using train set residuals to know the historical variance
    train_preds = delay_model.predict(X_train_scaled)
    conf_estimator.fit(y_train, train_preds)
    
    print("Creating SiteSense Pipeline...")
    pipeline = SiteSensePipeline(processor, delay_model, risk_classifier, recommender, conf_estimator)
    
    print("\n--- Generating Output For Specific Input ---")
    df_raw = pd.read_csv("construction_progress_dataset.csv")
    
    while True:
        target_block = input("\nEnter Block ID (e.g., A, B) or 'q' to quit: ").strip()
        if target_block.lower() == 'q':
            break
            
        target_floor = input("Enter Floor No (e.g., 1, 2, 3): ").strip()
        target_day = input("Enter Day Number: ").strip()
        
        try:
            target_floor = int(target_floor)
            target_day = int(target_day)
        except ValueError:
            print("Invalid floor or day number. Please enter integers.")
            continue
            
        # Find the specific row in the dataset
        match = df_raw[(df_raw['block_id'] == target_block) & 
                       (df_raw['floor_no'] == target_floor) & 
                       (df_raw['day_number'] == target_day)]
                       
        if match.empty:
            print(f"No record found for Block {target_block}, Floor {target_floor}, Day {target_day}. Please try again.")
            continue
            
        # We take the first match if multiple exist
        sample_raw = match.iloc[0]
        
        input_features = {
            'day_number': sample_raw['day_number'],
            'workers_present': sample_raw['workers_present'],
            'equipment_count': sample_raw['equipment_count'],
            'cement_used': sample_raw['cement_used'],
            'steel_used': sample_raw['steel_used'],
            'bricks_used': sample_raw['bricks_used'],
            'weather_factor': sample_raw['weather_factor'],
            'previous_progress': sample_raw['previous_progress']
        }
        
        report = pipeline.generate_report(input_features, original_row=sample_raw.to_dict())
        print("\n" + report + "\n")

if __name__ == "__main__":
    main()
