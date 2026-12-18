"""ML prediction, batch scoring, and explainability service."""

from functools import lru_cache
from typing import Any, Dict, List, Tuple

import joblib
import numpy as np
import pandas as pd

from backend.core.config import settings
from backend.schemas.churn import (
    BatchCustomerResult,
    BatchPredictionResponse,
    BatchPredictionSummary,
    CustomerInput,
    FactorAttribution,
    PredictionResponse,
)

FEATURE_COLUMNS: List[str] = [
    "gender",
    "SeniorCitizen",
    "Partner",
    "Dependents",
    "tenure",
    "PhoneService",
    "MultipleLines",
    "InternetService",
    "OnlineSecurity",
    "OnlineBackup",
    "DeviceProtection",
    "TechSupport",
    "StreamingTV",
    "StreamingMovies",
    "Contract",
    "PaperlessBilling",
    "PaymentMethod",
    "MonthlyCharges",
    "TotalCharges",
]


@lru_cache(maxsize=1)
def get_model_pipeline():
    """Load and cache the fitted scikit-learn preprocessing + Random Forest pipeline."""
    if not settings.MODEL_PATH.exists():
        raise FileNotFoundError(f"Trained model pipeline not found at {settings.MODEL_PATH}")
    return joblib.load(settings.MODEL_PATH)


def classify_risk(probability: float) -> str:
    """Map calibrated churn probability to Low / Medium / High risk tiers."""
    if probability >= 0.65:
        return "High"
    if probability >= 0.35:
        return "Medium"
    return "Low"


def _confidence_note(probability: float) -> str:
    """Provide an honest, calibrated interpretation of the predicted probability."""
    distance = abs(probability - 0.5)
    if distance >= 0.30:
        return (
            f"Strong signal ({probability * 100:.1f}% estimated churn probability). "
            "Score sits well away from the 50% decision boundary on a calibrated Random Forest."
        )
    if distance >= 0.15:
        return (
            f"Moderate signal ({probability * 100:.1f}% estimated churn probability). "
            "Customer exhibits mixed retention and risk indicators."
        )
    return (
        f"Borderline case ({probability * 100:.1f}% estimated churn probability). "
        "Close to the 50% threshold; combine with revenue value before costly outreach."
    )


@lru_cache(maxsize=1)
def get_grouped_feature_importances() -> Dict[str, float]:
    """Aggregate Random Forest feature importances back to the 19 original input columns."""
    pipe = get_model_pipeline()
    feature_names = pipe.named_steps["preprocessor"].get_feature_names_out()
    importances = pipe.named_steps["classifier"].feature_importances_

    grouped: Dict[str, float] = {col: 0.0 for col in FEATURE_COLUMNS}
    for fname, imp in zip(feature_names, importances):
        # Names look like 'num__tenure' or 'cat__Contract_Month-to-month'
        raw_name = fname.split("__", 1)[-1]
        matched = None
        for col in FEATURE_COLUMNS:
            if raw_name == col or raw_name.startswith(f"{col}_"):
                matched = col
                break
        if matched:
            grouped[matched] += float(imp)
    return grouped


def _explain_customer_factors(record: Dict[str, Any]) -> Tuple[List[FactorAttribution], List[str]]:
    """Generate customer-specific factor attributions and retention recommendations."""
    importances = get_grouped_feature_importances()
    factors: List[FactorAttribution] = []
    recs: List[str] = []

    # Contract
    contract = record["Contract"]
    if contract == "Month-to-month":
        factors.append(FactorAttribution(
            feature="Contract", value=contract, importance=round(importances["Contract"], 4),
            direction="increases_risk",
            explanation="Month-to-month contracts have the highest churn rate (42.7%) due to zero switching penalty.",
        ))
        recs.append("Offer a 1-year contract upgrade incentive (e.g., waived fee or loyalty bill credit).")
    else:
        factors.append(FactorAttribution(
            feature="Contract", value=contract, importance=round(importances["Contract"], 4),
            direction="reduces_risk",
            explanation=f"{contract} contracts historically exhibit much lower churn (<12%).",
        ))

    # Tenure
    tenure = int(record["tenure"])
    if tenure <= 12:
        factors.append(FactorAttribution(
            feature="tenure", value=f"{tenure} months", importance=round(importances["tenure"], 4),
            direction="increases_risk",
            explanation="Early-tenure customers (0–12m) churn at 47.4% as habits and service trust are still forming.",
        ))
        recs.append("Enroll in a 30/60/90-day proactive onboarding check-in program.")
    elif tenure >= 37:
        factors.append(FactorAttribution(
            feature="tenure", value=f"{tenure} months", importance=round(importances["tenure"], 4),
            direction="reduces_risk",
            explanation="Long-term tenure (37+ months) strongly correlates with customer retention (11.9% churn).",
        ))
    else:
        factors.append(FactorAttribution(
            feature="tenure", value=f"{tenure} months", importance=round(importances["tenure"], 4),
            direction="neutral",
            explanation="Medium-term tenure (13–36 months) sits near the overall portfolio churn baseline.",
        ))

    # InternetService
    internet = record["InternetService"]
    if internet == "Fiber optic":
        factors.append(FactorAttribution(
            feature="InternetService", value=internet, importance=round(importances["InternetService"], 4),
            direction="increases_risk",
            explanation="Fiber-optic subscribers show elevated churn (41.9%) alongside higher monthly bills.",
        ))
        recs.append("Run a fiber connection quality & price-value check; consider bundling add-ons.")
    elif internet == "No":
        factors.append(FactorAttribution(
            feature="InternetService", value=internet, importance=round(importances["InternetService"], 4),
            direction="reduces_risk",
            explanation="Phone-only subscribers without internet have the lowest churn rate (7.4%).",
        ))
    else:
        factors.append(FactorAttribution(
            feature="InternetService", value=internet, importance=round(importances["InternetService"], 4),
            direction="reduces_risk",
            explanation="DSL subscribers churn at a lower rate (19.0%) than fiber-optic peers.",
        ))

    # MonthlyCharges
    mc = float(record["MonthlyCharges"])
    if mc >= 70.0:
        factors.append(FactorAttribution(
            feature="MonthlyCharges", value=f"${mc:.2f}", importance=round(importances["MonthlyCharges"], 4),
            direction="increases_risk",
            explanation="Monthly charges above $70 are associated with higher churn sensitivity.",
        ))
    else:
        factors.append(FactorAttribution(
            feature="MonthlyCharges", value=f"${mc:.2f}", importance=round(importances["MonthlyCharges"], 4),
            direction="reduces_risk",
            explanation="Moderate monthly billing (<$70) is associated with lower churn risk.",
        ))

    # OnlineSecurity & TechSupport
    if record["OnlineSecurity"] == "No":
        factors.append(FactorAttribution(
            feature="OnlineSecurity", value="No", importance=round(importances["OnlineSecurity"], 4),
            direction="increases_risk",
            explanation="Internet customers without Online Security churn at 41.8% vs. 14.6% with it.",
        ))
        recs.append("Offer a complimentary 3-month Online Security trial to increase service stickiness.")
    if record["TechSupport"] == "No":
        factors.append(FactorAttribution(
            feature="TechSupport", value="No", importance=round(importances["TechSupport"], 4),
            direction="increases_risk",
            explanation="Customers lacking Tech Support churn at 41.6% vs. 15.2% with Tech Support.",
        ))
        recs.append("Provide priority Tech Support access or a bundled support add-on.")

    # PaymentMethod
    pm = record["PaymentMethod"]
    if pm == "Electronic check":
        factors.append(FactorAttribution(
            feature="PaymentMethod", value=pm, importance=round(importances["PaymentMethod"], 4),
            direction="increases_risk",
            explanation="Electronic check users exhibit 45.3% churn vs. ~16% for automatic payment methods.",
        ))
        recs.append("Incentivize switching from Electronic Check to automatic bank/card billing.")

    if not recs:
        recs.append("Maintain standard loyalty engagement; no urgent churn intervention required.")

    factors.sort(key=lambda f: f.importance, reverse=True)
    return factors[:6], recs[:4]


def predict_single(payload: CustomerInput) -> PredictionResponse:
    """Run single-customer churn prediction using the cached ML pipeline."""
    pipe = get_model_pipeline()
    record = payload.model_dump()
    df_row = pd.DataFrame([{col: record[col] for col in FEATURE_COLUMNS}])
    df_row["TotalCharges"] = pd.to_numeric(df_row["TotalCharges"], errors="coerce")

    proba = float(pipe.predict_proba(df_row)[0, 1])
    pred = bool(proba >= 0.5)
    risk_cat = classify_risk(proba)
    factors, recs = _explain_customer_factors(record)

    return PredictionResponse(
        customer_id=payload.customerID,
        churn_probability=round(proba, 4),
        risk_score_pct=round(proba * 100, 1),
        predicted_churn=pred,
        risk_category=risk_cat,
        confidence_note=_confidence_note(proba),
        top_factors=factors,
        recommendations=recs,
    )


def predict_batch(df_raw: pd.DataFrame) -> BatchPredictionResponse:
    """Validate uploaded CSV DataFrame and run vectorized batch predictions."""
    missing_cols = [col for col in FEATURE_COLUMNS if col not in df_raw.columns]
    if missing_cols:
        raise ValueError(f"Missing required CSV columns: {', '.join(missing_cols)}")
    if df_raw.empty:
        raise ValueError("Uploaded CSV contains no rows.")

    pipe = get_model_pipeline()
    df_features = df_raw[FEATURE_COLUMNS].copy()
    df_features["TotalCharges"] = pd.to_numeric(df_features["TotalCharges"], errors="coerce")
    df_features["MonthlyCharges"] = pd.to_numeric(df_features["MonthlyCharges"], errors="coerce")
    df_features["tenure"] = pd.to_numeric(df_features["tenure"], errors="coerce")
    df_features["SeniorCitizen"] = pd.to_numeric(df_features["SeniorCitizen"], errors="coerce")

    if df_features["MonthlyCharges"].isna().any() or df_features["tenure"].isna().any():
        raise ValueError("Columns 'MonthlyCharges' and 'tenure' must contain valid numeric values.")

    probs = pipe.predict_proba(df_features)[:, 1]
    preds = probs >= 0.5

    results: List[BatchCustomerResult] = []
    high_count = medium_count = low_count = 0
    high_risk_rev = 0.0

    has_id = "customerID" in df_raw.columns
    for idx in range(len(df_raw)):
        p = float(probs[idx])
        cat = classify_risk(p)
        mc = float(df_features.iloc[idx]["MonthlyCharges"])
        if cat == "High":
            high_count += 1
            high_risk_rev += mc
        elif cat == "Medium":
            medium_count += 1
        else:
            low_count += 1

        results.append(
            BatchCustomerResult(
                row_index=idx + 1,
                customer_id=str(df_raw.iloc[idx]["customerID"]) if has_id else None,
                contract=str(df_features.iloc[idx]["Contract"]),
                tenure=int(df_features.iloc[idx]["tenure"]),
                monthly_charges=round(mc, 2),
                churn_probability=round(p, 4),
                risk_score_pct=round(p * 100, 1),
                predicted_churn=bool(preds[idx]),
                risk_category=cat,
            )
        )

    summary = BatchPredictionSummary(
        total_records=len(results),
        predicted_churn_count=int(preds.sum()),
        high_risk_count=high_count,
        medium_risk_count=medium_count,
        low_risk_count=low_count,
        average_churn_probability=round(float(np.mean(probs)), 4),
        high_risk_monthly_revenue=round(high_risk_rev, 2),
    )
    return BatchPredictionResponse(summary=summary, results=results)
