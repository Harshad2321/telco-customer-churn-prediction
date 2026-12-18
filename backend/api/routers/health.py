"""Health check router."""

from fastapi import APIRouter
from backend.core.config import settings
from backend.services.prediction_service import get_model_pipeline

router = APIRouter(tags=["Health"])


@router.get("/health")
def health_check():
    """Verify API availability and confirm ML model pipeline is loaded."""
    pipe = get_model_pipeline()
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "model_loaded": pipe is not None,
    }
