"""Tests for ChurnIQ FastAPI endpoints, ML pipeline, and retention formulas."""

import io
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.schemas.churn import RetentionSimulationRequest
from backend.services.prediction_service import FEATURE_COLUMNS, get_model_pipeline
from backend.services.retention_service import simulate_retention_campaign


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def test_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "healthy"
    assert data["model_loaded"] is True


def test_model_schema_compatibility():
    pipe = get_model_pipeline()
    pre = pipe.named_steps["preprocessor"]
    model_cols = list(pre.transformers_[0][2]) + list(pre.transformers_[1][2])
    assert set(model_cols) == set(FEATURE_COLUMNS)
    assert "customerID" not in model_cols
    assert "Churn" not in model_cols


def test_dashboard_overview_kpis(client):
    res = client.get("/api/dashboard/overview")
    assert res.status_code == 200
    kpis = res.json()["kpis"]
    assert kpis["total_customers"] == 7043
    assert kpis["churned_customers"] == 1869
    assert kpis["churn_rate_pct"] == 26.54
    assert kpis["total_monthly_revenue"] == 456116.6
    assert kpis["revenue_at_risk"] == 139130.85

    # Filtered request
    filtered = client.get("/api/dashboard/overview?contract=Month-to-month")
    assert filtered.status_code == 200
    assert filtered.json()["kpis"]["total_customers"] == 3875


def test_analytics_endpoints(client):
    for ep in ("/api/analytics/churn", "/api/analytics/segments", "/api/analytics/revenue"):
        res = client.get(ep)
        assert res.status_code == 200
    churn_data = client.get("/api/analytics/churn").json()
    assert len(churn_data["insights"]) >= 4
    assert churn_data["chi_square_tests"][0]["Feature"] == "Contract"


def test_customers_explorer_and_detail(client):
    res = client.get("/api/customers?page=1&page_size=10")
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 7043
    assert len(body["items"]) == 10
    cid = body["items"][0]["customerID"]

    detail = client.get(f"/api/customers/{cid}")
    assert detail.status_code == 200
    assert detail.json()["customerID"] == cid
    assert "Churn" in detail.json()
    assert "PredictedProbability" in detail.json()

    missing = client.get("/api/customers/NON_EXISTENT_ID")
    assert missing.status_code == 404


def test_single_prediction_and_history(client):
    payload = {
        "customerID": "TEST-001",
        "gender": "Female",
        "SeniorCitizen": 0,
        "Partner": "No",
        "Dependents": "No",
        "tenure": 2,
        "PhoneService": "Yes",
        "MultipleLines": "No",
        "InternetService": "Fiber optic",
        "OnlineSecurity": "No",
        "OnlineBackup": "No",
        "DeviceProtection": "No",
        "TechSupport": "No",
        "StreamingTV": "Yes",
        "StreamingMovies": "No",
        "Contract": "Month-to-month",
        "PaperlessBilling": "Yes",
        "PaymentMethod": "Electronic check",
        "MonthlyCharges": 85.5,
        "TotalCharges": 171.0,
    }
    res = client.post("/api/predict", json=payload)
    assert res.status_code == 200
    data = res.json()
    assert 0.0 <= data["churn_probability"] <= 1.0
    assert data["risk_category"] in ("Low", "Medium", "High")
    assert len(data["top_factors"]) > 0
    assert len(data["recommendations"]) > 0

    hist = client.get("/api/predictions/history")
    assert hist.status_code == 200
    assert any(row["customer_id"] == "TEST-001" for row in hist.json())


def test_batch_prediction_valid_and_invalid(client):
    raw_df = pd.read_csv("data/WA_Fn-UseC_-Telco-Customer-Churn.csv").head(5)
    csv_buf = io.BytesIO()
    raw_df.to_csv(csv_buf, index=False)
    csv_buf.seek(0)

    res = client.post(
        "/api/predict/batch",
        files={"file": ("sample.csv", csv_buf, "text/csv")},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["summary"]["total_records"] == 5
    assert len(body["results"]) == 5

    # Missing required columns should return 400
    bad_buf = io.BytesIO(b"customerID,tenure\n123,5\n")
    bad_res = client.post(
        "/api/predict/batch",
        files={"file": ("bad.csv", bad_buf, "text/csv")},
    )
    assert bad_res.status_code == 400


def test_retention_simulator_formulas(client):
    req = RetentionSimulationRequest(
        segment_name="Month-to-month New",
        targeted_customers=1000,
        offer_cost_per_customer=25.0,
        expected_uplift=0.20,
        monthly_revenue=70.0,
        retention_duration=6,
        contribution_margin=0.70,
    )
    sim = simulate_retention_campaign(req)
    assert sim.customers_saved == 200.0
    assert sim.gross_revenue_retained == 84000.0
    assert sim.total_offer_cost == 25000.0
    assert sim.net_benefit == 33800.0
    assert sim.roi_pct == 135.2

    res = client.post("/api/retention/simulate", json=req.model_dump())
    assert res.status_code == 200
    assert res.json()["net_benefit"] == 33800.0


def test_models_performance(client):
    res = client.get("/api/models/performance")
    assert res.status_code == 200
    data = res.json()
    rf = next(m for m in data["models"] if m["selected"])
    assert rf["f1_score"] == 0.6243
    assert rf["roc_auc"] == 0.8388
    assert rf["recall"] == 0.7620
