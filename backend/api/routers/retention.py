"""Retention strategy simulator router."""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from backend.database.db import get_db
from backend.database.models import RetentionSimulation
from backend.schemas.churn import RetentionSimulationRequest, RetentionSimulationResponse
from backend.services.retention_service import simulate_retention_campaign

router = APIRouter(prefix="/retention", tags=["Retention"])


@router.post("/simulate", response_model=RetentionSimulationResponse)
def simulate_retention(payload: RetentionSimulationRequest, db: Session = Depends(get_db)):
    """Simulate retention campaign ROI and save the scenario to SQLite."""
    res = simulate_retention_campaign(payload)
    row = RetentionSimulation(
        segment_name=res.segment_name,
        targeted_customers=res.targeted_customers,
        offer_cost_per_customer=res.offer_cost_per_customer,
        expected_uplift=res.expected_uplift,
        monthly_revenue=res.monthly_revenue,
        retention_duration=res.retention_duration,
        contribution_margin=res.contribution_margin,
        customers_saved=res.customers_saved,
        gross_revenue_retained=res.gross_revenue_retained,
        total_offer_cost=res.total_offer_cost,
        net_benefit=res.net_benefit,
        roi_pct=res.roi_pct,
        break_even_uplift=res.break_even_uplift,
    )
    db.add(row)
    db.commit()
    return res


@router.get("/history")
def simulation_history(limit: int = 20, db: Session = Depends(get_db)):
    """Return recent saved retention campaign simulations."""
    rows = (
        db.query(RetentionSimulation)
        .order_by(RetentionSimulation.created_at.desc())
        .limit(min(limit, 50))
        .all()
    )
    return [
        {
            "id": r.id,
            "created_at": r.created_at.isoformat(),
            "segment_name": r.segment_name,
            "targeted_customers": r.targeted_customers,
            "customers_saved": r.customers_saved,
            "total_offer_cost": r.total_offer_cost,
            "net_benefit": r.net_benefit,
            "roi_pct": r.roi_pct,
        }
        for r in rows
    ]
