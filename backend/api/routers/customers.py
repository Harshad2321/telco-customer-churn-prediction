"""Customer explorer router."""

from typing import Optional
from fastapi import APIRouter, HTTPException, Query
from backend.services.analytics_service import get_customer_detail, query_customers

router = APIRouter(prefix="/customers", tags=["Customers"])


@router.get("")
def list_customers(
    search: Optional[str] = Query(default=None),
    contract: Optional[str] = Query(default="All"),
    risk_category: Optional[str] = Query(default="All"),
    churn_status: Optional[str] = Query(default="All"),
    sort_by: str = Query(default="PredictedProbability"),
    sort_dir: str = Query(default="desc"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=5, le=100),
):
    """Search, filter, sort, and paginate customer records."""
    return query_customers(
        search=search,
        contract=contract,
        risk_category=risk_category,
        churn_status=churn_status,
        sort_by=sort_by,
        sort_dir=sort_dir,
        page=page,
        page_size=page_size,
    )


@router.get("/{customer_id}")
def customer_detail(customer_id: str):
    """Return full customer attributes, historical churn status, and predicted risk."""
    detail = get_customer_detail(customer_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"Customer '{customer_id}' not found.")
    return detail
