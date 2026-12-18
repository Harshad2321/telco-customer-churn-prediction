"""Pydantic request and response models with strict dataset-schema validation."""

from typing import List, Literal, Optional
from pydantic import BaseModel, Field


class CustomerInput(BaseModel):
    customerID: Optional[str] = Field(default=None, description="Optional customer identifier (never used as a feature)")
    gender: Literal["Female", "Male"]
    SeniorCitizen: Literal[0, 1]
    Partner: Literal["Yes", "No"]
    Dependents: Literal["Yes", "No"]
    tenure: int = Field(ge=0, le=120)
    PhoneService: Literal["Yes", "No"]
    MultipleLines: Literal["Yes", "No", "No phone service"]
    InternetService: Literal["DSL", "Fiber optic", "No"]
    OnlineSecurity: Literal["Yes", "No", "No internet service"]
    OnlineBackup: Literal["Yes", "No", "No internet service"]
    DeviceProtection: Literal["Yes", "No", "No internet service"]
    TechSupport: Literal["Yes", "No", "No internet service"]
    StreamingTV: Literal["Yes", "No", "No internet service"]
    StreamingMovies: Literal["Yes", "No", "No internet service"]
    Contract: Literal["Month-to-month", "One year", "Two year"]
    PaperlessBilling: Literal["Yes", "No"]
    PaymentMethod: Literal[
        "Electronic check",
        "Mailed check",
        "Bank transfer (automatic)",
        "Credit card (automatic)",
    ]
    MonthlyCharges: float = Field(ge=0.0, le=500.0)
    TotalCharges: Optional[float] = Field(default=None, ge=0.0, le=50000.0)


class FactorAttribution(BaseModel):
    feature: str
    value: str
    importance: float
    direction: Literal["increases_risk", "reduces_risk", "neutral"]
    explanation: str


class PredictionResponse(BaseModel):
    customer_id: Optional[str] = None
    churn_probability: float
    risk_score_pct: float
    predicted_churn: bool
    risk_category: Literal["Low", "Medium", "High"]
    confidence_note: str
    top_factors: List[FactorAttribution]
    recommendations: List[str]


class BatchCustomerResult(BaseModel):
    row_index: int
    customer_id: Optional[str]
    contract: str
    tenure: int
    monthly_charges: float
    churn_probability: float
    risk_score_pct: float
    predicted_churn: bool
    risk_category: Literal["Low", "Medium", "High"]


class BatchPredictionSummary(BaseModel):
    total_records: int
    predicted_churn_count: int
    high_risk_count: int
    medium_risk_count: int
    low_risk_count: int
    average_churn_probability: float
    high_risk_monthly_revenue: float


class BatchPredictionResponse(BaseModel):
    summary: BatchPredictionSummary
    results: List[BatchCustomerResult]


class RetentionSimulationRequest(BaseModel):
    segment_name: str = Field(min_length=1, max_length=128)
    targeted_customers: int = Field(ge=1, le=1000000)
    offer_cost_per_customer: float = Field(ge=0.0, le=10000.0)
    expected_uplift: float = Field(gt=0.0, le=1.0, description="Proportion, e.g. 0.15 for 15%")
    monthly_revenue: float = Field(gt=0.0, le=10000.0)
    retention_duration: int = Field(ge=1, le=60, description="Months")
    contribution_margin: float = Field(gt=0.0, le=1.0, description="Proportion, e.g. 0.70 for 70%")


class RetentionSimulationResponse(BaseModel):
    segment_name: str
    targeted_customers: int
    offer_cost_per_customer: float
    expected_uplift: float
    monthly_revenue: float
    retention_duration: int
    contribution_margin: float
    customers_saved: float
    gross_revenue_retained: float
    total_offer_cost: float
    net_benefit: float
    roi_pct: float
    break_even_uplift: float
    scenario_disclaimer: str
