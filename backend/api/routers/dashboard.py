"""Overview dashboard router."""

from typing import Optional
from fastapi import APIRouter, Query
from backend.services.analytics_service import get_dashboard_overview

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/overview")
def dashboard_overview(
    contract: Optional[str] = Query(default="All"),
    internet_service: Optional[str] = Query(default="All"),
    tenure_group: Optional[str] = Query(default="All"),
    payment_method: Optional[str] = Query(default="All"),
    gender: Optional[str] = Query(default="All"),
    senior_citizen: Optional[str] = Query(default="All"),
):
    """Return filtered KPI cards and chart series for the Overview Dashboard."""
    return get_dashboard_overview(
        contract=contract,
        internet_service=internet_service,
        tenure_group=tenure_group,
        payment_method=payment_method,
        gender=gender,
        senior_citizen=senior_citizen,
    )
