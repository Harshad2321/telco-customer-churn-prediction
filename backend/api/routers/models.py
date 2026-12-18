"""ML model performance router."""

from fastapi import APIRouter
from backend.services.analytics_service import get_model_performance_data

router = APIRouter(prefix="/models", tags=["Models"])


@router.get("/performance")
def model_performance():
    """Return verified model comparison metrics, confusion matrix, ROC/PR curves, and feature importance."""
    return get_model_performance_data()
