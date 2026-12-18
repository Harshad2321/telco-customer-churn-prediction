"""SQLAlchemy ORM models for prediction history and retention simulations."""

from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, Integer, String, Text

from backend.database.db import Base


class PredictionHistory(Base):
    __tablename__ = "prediction_history"

    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    customer_id = Column(String(64), nullable=True)
    contract = Column(String(32), nullable=False)
    tenure = Column(Integer, nullable=False)
    monthly_charges = Column(Float, nullable=False)
    internet_service = Column(String(32), nullable=False)
    churn_probability = Column(Float, nullable=False)
    predicted_churn = Column(Boolean, nullable=False)
    risk_category = Column(String(16), nullable=False)
    input_payload = Column(Text, nullable=False)


class RetentionSimulation(Base):
    __tablename__ = "retention_simulations"

    id = Column(Integer, primary_key=True, index=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    segment_name = Column(String(128), nullable=False)
    targeted_customers = Column(Integer, nullable=False)
    offer_cost_per_customer = Column(Float, nullable=False)
    expected_uplift = Column(Float, nullable=False)
    monthly_revenue = Column(Float, nullable=False)
    retention_duration = Column(Integer, nullable=False)
    contribution_margin = Column(Float, nullable=False)
    customers_saved = Column(Float, nullable=False)
    gross_revenue_retained = Column(Float, nullable=False)
    total_offer_cost = Column(Float, nullable=False)
    net_benefit = Column(Float, nullable=False)
    roi_pct = Column(Float, nullable=False)
    break_even_uplift = Column(Float, nullable=False)
