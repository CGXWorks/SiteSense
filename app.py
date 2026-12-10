import os
import io
import pandas as pd
from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from data_processor import DataProcessor
from models import DelayModel, RiskClassifier
from recommendation_engine import RecommendationEngine
from confidence_estimator import ConfidenceEstimator
from sitesense_pipeline import SiteSensePipeline

app = FastAPI(title="SiteSense ML API", description="Backend for construction delay prediction.")

# Allow CORS for local React development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # In production, lock this down
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global pipeline instance
pipeline = None

@app.on_event("startup")
def load_models():
    global pipeline
    print("Initializing ML Pipeline...")
    # NOTE: In a real system, we'd load pre-trained .pkl / .json model weights instead of retraining on boot!
    # For this localized interactive demo, we train on startup to guarantee weights are fresh.
    processor = DataProcessor(file_path="construction_progress_dataset.csv")
    if not os.path.exists("construction_progress_dataset.csv"):
        print("WARNING: default CSV missing for startup train.")
        
    X_train_scaled, X_test_scaled, y_train, y_test, X_train, X_test = processor.load_and_preprocess()
    
    delay_model = DelayModel()
    delay_model.train(X_train_scaled, y_train)
    
    risk_classifier = RiskClassifier()
    risk_classifier.train(X_train_scaled, y_train)
    
    recommender = RecommendationEngine(delay_model, processor)
    
    conf_estimator = ConfidenceEstimator()
    train_preds = delay_model.predict(X_train_scaled)
    conf_estimator.fit(y_train, train_preds)
    
    pipeline = SiteSensePipeline(processor, delay_model, risk_classifier, recommender, conf_estimator)
    print("Pipeline ready!")


@app.post("/predict")
async def predict_delay(
    file: UploadFile = File(...),
    block_id: str = Form(...),
    floor_number: int = Form(...),
    day_number: int = Form(...)
):
    if not file.filename.endswith('.csv'):
        raise HTTPException(status_code=400, detail="Invalid file format. Please upload a CSV.")
        
    try:
        contents = await file.read()
        df = pd.read_csv(io.BytesIO(contents))
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to read CSV: {str(e)}")
        
    # Validation
    required_cols = ['block_id', 'floor_no', 'day_number', 'workers_present', 
                     'equipment_count', 'cement_used', 'steel_used', 'bricks_used', 
                     'weather_factor', 'previous_progress']
    for col in required_cols:
        if col not in df.columns:
            raise HTTPException(status_code=400, detail=f"Missing required col in CSV: {col}")

    # Extract target row
    match = df[(df['block_id'] == block_id) & 
               (df['floor_no'] == floor_number) & 
               (df['day_number'] == day_number)]
               
    if match.empty:
        raise HTTPException(status_code=404, detail=f"Record not found for Block {block_id}, Floor {floor_number}, Day {day_number}")

    # Get first match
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
    
    try:
        report_dict = pipeline.generate_dict_report(input_features, original_row=sample_raw.to_dict())
        return report_dict
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Model prediction failed: {str(e)}")
