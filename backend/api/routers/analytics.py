"""Customer analytics, segmentation, and revenue exposure router."""

from fastapi import APIRouter
from backend.services.analytics_service import (
    get_churn_analytics,
    get_revenue_analytics,
    get_segments_data,
)

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/churn")
def analytics_churn():
    """Return statistical tests and dynamically computed churn insights."""
    return get_churn_analytics()


@router.get("/segments")
def analytics_segments():
    """Return ranked customer segments and Contract x Tenure priority matrix."""
    return get_segments_data()


@router.get("/revenue")
def analytics_revenue():
    """Return monthly revenue exposure metrics across key dimensions."""
    return get_revenue_analytics()
