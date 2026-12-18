"""Single prediction, batch CSV prediction, and prediction history router."""

import io
import json
import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.database.models import PredictionHistory
from backend.schemas.churn import BatchPredictionResponse, CustomerInput, PredictionResponse
from backend.services.prediction_service import predict_batch, predict_single

router = APIRouter(tags=["Predictions"])


@router.post("/predict", response_model=PredictionResponse)
def predict_customer(payload: CustomerInput, db: Session = Depends(get_db)):
    """Predict churn probability for a single customer and persist to SQLite history."""
    result = predict_single(payload)
    history_row = PredictionHistory(
        customer_id=payload.customerID,
        contract=payload.Contract,
        tenure=payload.tenure,
        monthly_charges=payload.MonthlyCharges,
        internet_service=payload.InternetService,
        churn_probability=result.churn_probability,
        predicted_churn=result.predicted_churn,
        risk_category=result.risk_category,
        input_payload=json.dumps(payload.model_dump()),
    )
    db.add(history_row)
    db.commit()
    return result


@router.post("/predict/batch", response_model=BatchPredictionResponse)
async def predict_customers_batch(file: UploadFile = File(...)):
    """Validate an uploaded CSV file and return batch churn predictions."""
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a valid .csv file.")
    try:
        raw_bytes = await file.read()
        df_raw = pd.read_csv(io.BytesIO(raw_bytes))
        return predict_batch(df_raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to parse CSV: {exc}")


@router.get("/predictions/history")
def get_prediction_history(limit: int = 25, db: Session = Depends(get_db)):
    """Return recent single-customer predictions stored in SQLite."""
    rows = (
        db.query(PredictionHistory)
        .order_by(PredictionHistory.created_at.desc())
        .limit(min(limit, 100))
        .all()
    )
    return [
        {
            "id": r.id,
            "created_at": r.created_at.isoformat(),
            "customer_id": r.customer_id,
            "contract": r.contract,
            "tenure": r.tenure,
            "monthly_charges": r.monthly_charges,
            "internet_service": r.internet_service,
            "churn_probability": r.churn_probability,
            "predicted_churn": r.predicted_churn,
            "risk_category": r.risk_category,
        }
        for r in rows
    ]
