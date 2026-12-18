"""Retention campaign ROI and break-even scenario simulation service."""

from backend.schemas.churn import RetentionSimulationRequest, RetentionSimulationResponse


def simulate_retention_campaign(req: RetentionSimulationRequest) -> RetentionSimulationResponse:
    """Compute scenario-based retention campaign ROI and break-even uplift."""
    customers_saved = req.targeted_customers * req.expected_uplift
    gross_revenue_retained = customers_saved * req.monthly_revenue * req.retention_duration
    total_offer_cost = req.targeted_customers * req.offer_cost_per_customer
    net_benefit = (gross_revenue_retained * req.contribution_margin) - total_offer_cost

    roi_pct = (net_benefit / total_offer_cost * 100.0) if total_offer_cost > 0 else 0.0

    denom = req.targeted_customers * req.monthly_revenue * req.retention_duration * req.contribution_margin
    break_even_uplift = (total_offer_cost / denom) if denom > 0 else 0.0

    return RetentionSimulationResponse(
        segment_name=req.segment_name,
        targeted_customers=req.targeted_customers,
        offer_cost_per_customer=round(req.offer_cost_per_customer, 2),
        expected_uplift=round(req.expected_uplift, 4),
        monthly_revenue=round(req.monthly_revenue, 2),
        retention_duration=req.retention_duration,
        contribution_margin=round(req.contribution_margin, 4),
        customers_saved=round(customers_saved, 1),
        gross_revenue_retained=round(gross_revenue_retained, 2),
        total_offer_cost=round(total_offer_cost, 2),
        net_benefit=round(net_benefit, 2),
        roi_pct=round(roi_pct, 2),
        break_even_uplift=round(break_even_uplift, 4),
        scenario_disclaimer=(
            "Scenario estimate only — not a guaranteed financial outcome. "
            "Actual retention lift and net ROI must be validated via controlled A/B testing."
        ),
    )
