"""FastAPI application for Banking ML predictions."""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import pandas as pd
import logging
from pathlib import Path

from app.config import settings
from app.models.decision_tree import BankingDecisionTree
from app.database import save_prediction, init_database

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Banking ML Prediction API",
    description="API for predicting banking campaign success using Decision Tree",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global model instance
model: Optional[BankingDecisionTree] = None


# Pydantic models for request/response
class PredictionRequest(BaseModel):
    """Request model for single prediction."""
    age: int = Field(..., ge=18, le=100, description="Client age")
    job: str = Field(..., description="Type of job")
    marital: str = Field(..., description="Marital status")
    education: str = Field(..., description="Education level")
    default: str = Field(default="no", description="Has credit in default?")
    housing: str = Field(default="no", description="Has housing loan?")
    loan: str = Field(default="no", description="Has personal loan?")
    contact: str = Field(..., description="Contact communication type")
    month: str = Field(..., description="Last contact month")
    day: int = Field(default=1, ge=1, le=31, description="Last contact day of month")
    duration: int = Field(..., ge=0, description="Last contact duration in seconds")
    campaign: int = Field(..., ge=1, description="Number of contacts during this campaign")
    pdays: int = Field(default=999, description="Number of days since last contact")
    previous: int = Field(default=0, ge=0, description="Number of contacts before this campaign")
    poutcome: str = Field(default="unknown", description="Outcome of previous campaign")
    emp_var_rate: Optional[float] = Field(default=0.0, description="Employment variation rate")
    cons_price_idx: Optional[float] = Field(default=0.0, description="Consumer price index")
    cons_conf_idx: Optional[float] = Field(default=0.0, description="Consumer confidence index")
    euribor3m: Optional[float] = Field(default=0.0, description="Euribor 3 month rate")
    nr_employed: Optional[float] = Field(default=0.0, description="Number of employees")


class PredictionResponse(BaseModel):
    """Response model for prediction."""
    prediction: int = Field(..., description="Predicted class (0=no, 1=yes)")
    probability: float = Field(..., description="Probability of positive class")
    confidence: str = Field(..., description="Confidence level")


class BatchPredictionRequest(BaseModel):
    """Request model for batch predictions."""
    data: List[PredictionRequest]


class BatchPredictionResponse(BaseModel):
    """Response model for batch predictions."""
    predictions: List[Dict[str, Any]]


class ModelMetricsResponse(BaseModel):
    """Response model for model metrics."""
    metrics: Dict[str, Any]
    feature_importance: Dict[str, float]


@app.on_event("startup")
async def startup_event():
    """Load model on startup and initialize database."""
    global model
    try:
        # Initialize database
        init_database()
        logger.info("Database initialized")
        
        # Load model
        if settings.MODEL_PATH.exists():
            model = BankingDecisionTree.load()
            logger.info("Model loaded successfully")
        else:
            logger.warning("Model file not found. Please train the model first.")
    except Exception as e:
        logger.error(f"Error loading model: {e}")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Banking ML Prediction API",
        "version": "1.0.0",
        "status": "running",
        "model_loaded": model is not None and model.is_trained
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "model_loaded": model is not None and model.is_trained
    }


@app.post("/predict", response_model=PredictionResponse)
async def predict(request: PredictionRequest):
    """
    Make a single prediction.
    
    Args:
        request: Prediction request with client features
        
    Returns:
        Prediction result with probability
    """
    if model is None or not model.is_trained:
        raise HTTPException(status_code=503, detail="Model not loaded. Please train the model first.")
    
    try:
        # Convert request to DataFrame
        df = pd.DataFrame([request.dict()])
        
        # Make prediction
        prediction = model.predict(df)[0]
        probabilities = model.predict_proba(df)[0]
        probability = float(probabilities[1])
        
        # Determine confidence
        if probability >= 0.7:
            confidence = "high"
        elif probability >= 0.5:
            confidence = "medium"
        else:
            confidence = "low"
        
        # Save prediction to database
        try:
            save_prediction(
                input_data=request.dict(),
                prediction=int(prediction),
                probability=probability,
                confidence=confidence
            )
        except Exception as db_error:
            logger.warning(f"Failed to save prediction to database: {db_error}")
        
        return PredictionResponse(
            prediction=int(prediction),
            probability=probability,
            confidence=confidence
        )
    except Exception as e:
        logger.error(f"Prediction error: {e}")
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")


@app.post("/predict/batch", response_model=BatchPredictionResponse)
async def predict_batch(request: BatchPredictionRequest):
    """
    Make batch predictions.
    
    Args:
        request: Batch prediction request
        
    Returns:
        Batch prediction results
    """
    if model is None or not model.is_trained:
        raise HTTPException(status_code=503, detail="Model not loaded. Please train the model first.")
    
    try:
        # Convert requests to DataFrame
        data = [item.dict() for item in request.data]
        df = pd.DataFrame(data)
        
        # Make predictions
        predictions = model.predict(df)
        probabilities = model.predict_proba(df)
        
        # Format results
        results = []
        for i, (pred, prob) in enumerate(zip(predictions, probabilities)):
            probability = float(prob[1])
            if probability >= 0.7:
                confidence = "high"
            elif probability >= 0.5:
                confidence = "medium"
            else:
                confidence = "low"
            
            results.append({
                "index": i,
                "prediction": int(pred),
                "probability": probability,
                "confidence": confidence
            })
        
        return BatchPredictionResponse(predictions=results)
    except Exception as e:
        logger.error(f"Batch prediction error: {e}")
        raise HTTPException(status_code=500, detail=f"Batch prediction failed: {str(e)}")


@app.get("/metrics", response_model=ModelMetricsResponse)
async def get_metrics():
    """
    Get model metrics and feature importance.
    
    Returns:
        Model metrics and feature importance
    """
    if model is None or not model.is_trained:
        raise HTTPException(status_code=503, detail="Model not loaded. Please train the model first.")
    
    try:
        feature_importance = model.get_feature_importance()
        
        # Load metrics if available (stored during training)
        metrics = {
            "model_type": "Decision Tree",
            "is_trained": model.is_trained,
            "feature_count": len(model.feature_names)
        }
        
        return ModelMetricsResponse(
            metrics=metrics,
            feature_importance=feature_importance
        )
    except Exception as e:
        logger.error(f"Error getting metrics: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to get metrics: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.API_HOST, port=settings.API_PORT)

