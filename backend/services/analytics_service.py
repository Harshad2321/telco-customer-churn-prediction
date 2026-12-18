"""Analytics, segmentation, customer explorer, and model-performance service."""

from functools import lru_cache
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix, precision_recall_curve, roc_curve
from sklearn.model_selection import train_test_split

from backend.core.config import settings
from backend.services.prediction_service import (
    FEATURE_COLUMNS,
    classify_risk,
    get_model_pipeline,
)
from src.business_analysis import build_revenue_exposure_table, compute_revenue_kpis
from src.data_cleaning import clean_telco_data, load_raw_data
from src.eda import run_chi_square_tests, run_numerical_comparisons
from src.segmentation import build_all_segments, build_priority_matrix


@lru_cache(maxsize=1)
def get_scored_dataset() -> pd.DataFrame:
    """Load, clean, and score the Telco dataset once at startup.

    Historical 'Churn' / 'ChurnFlag' is kept strictly separate from
    'PredictedProbability' / 'PredictedRiskCategory'.
    """
    raw = load_raw_data(settings.DATA_PATH)
    df = clean_telco_data(raw, impute_total_charges=False)

    pipe = get_model_pipeline()
    X_features = df[FEATURE_COLUMNS].copy()
    probs = pipe.predict_proba(X_features)[:, 1]
    df["PredictedProbability"] = np.round(probs, 4)
    df["PredictedRiskPct"] = np.round(probs * 100, 1)
    df["PredictedRiskCategory"] = [classify_risk(float(p)) for p in probs]
    return df


def _apply_filters(
    df: pd.DataFrame,
    contract: Optional[str] = None,
    internet_service: Optional[str] = None,
    tenure_group: Optional[str] = None,
    payment_method: Optional[str] = None,
    gender: Optional[str] = None,
    senior_citizen: Optional[str] = None,
) -> pd.DataFrame:
    filtered = df
    if contract and contract != "All":
        filtered = filtered[filtered["Contract"] == contract]
    if internet_service and internet_service != "All":
        filtered = filtered[filtered["InternetService"] == internet_service]
    if tenure_group and tenure_group != "All":
        filtered = filtered[filtered["TenureGroup"].astype(str) == tenure_group]
    if payment_method and payment_method != "All":
        filtered = filtered[filtered["PaymentMethod"] == payment_method]
    if gender and gender != "All":
        filtered = filtered[filtered["gender"] == gender]
    if senior_citizen and senior_citizen != "All":
        filtered = filtered[filtered["SeniorCitizenLabel"] == senior_citizen]
    return filtered


def _breakdown(df: pd.DataFrame, col: str, order: Optional[List[str]] = None) -> List[Dict[str, Any]]:
    if df.empty:
        return []
    grouped = (
        df.groupby(col, observed=False)
        .agg(
            customers=("customerID", "count"),
            churned=("ChurnFlag", "sum"),
            retained=("ChurnFlag", lambda s: int((s == 0).sum())),
            churn_rate_pct=("ChurnFlag", lambda s: round(float(s.mean() * 100), 2)),
            avg_monthly_charges=("MonthlyCharges", lambda s: round(float(s.mean()), 2)),
            churned_monthly_revenue=(
                "MonthlyCharges",
                lambda s: round(float(s[df.loc[s.index, "ChurnFlag"] == 1].sum()), 2),
            ),
        )
        .reset_index()
    )
    if order:
        grouped[col] = pd.Categorical(grouped[col].astype(str), categories=order, ordered=True)
        grouped = grouped.sort_values(col).dropna(subset=[col])
    else:
        grouped = grouped.sort_values("churn_rate_pct", ascending=False)

    return [
        {
            "name": str(row[col]),
            "customers": int(row["customers"]),
            "churned": int(row["churned"]),
            "retained": int(row["retained"]),
            "churn_rate_pct": float(row["churn_rate_pct"]),
            "avg_monthly_charges": float(row["avg_monthly_charges"]),
            "churned_monthly_revenue": float(row["churned_monthly_revenue"]),
        }
        for _, row in grouped.iterrows()
    ]


def get_dashboard_overview(
    contract: Optional[str] = None,
    internet_service: Optional[str] = None,
    tenure_group: Optional[str] = None,
    payment_method: Optional[str] = None,
    gender: Optional[str] = None,
    senior_citizen: Optional[str] = None,
) -> Dict[str, Any]:
    """Compute filtered dashboard KPIs and chart series."""
    df = _apply_filters(
        get_scored_dataset(),
        contract=contract,
        internet_service=internet_service,
        tenure_group=tenure_group,
        payment_method=payment_method,
        gender=gender,
        senior_citizen=senior_citizen,
    )

    if df.empty:
        return {
            "kpis": {
                "total_customers": 0,
                "churned_customers": 0,
                "retained_customers": 0,
                "churn_rate_pct": 0.0,
                "total_monthly_revenue": 0.0,
                "revenue_at_risk": 0.0,
                "avg_tenure_months": 0.0,
                "overall_arpu": 0.0,
            },
            "churn_split": [],
            "by_contract": [],
            "by_tenure": [],
            "by_internet": [],
            "by_payment": [],
            "monthly_charge_distribution": [],
            "high_risk_segments": [],
        }

    kpis = compute_revenue_kpis(df)
    kpis["avg_tenure_months"] = round(float(df["tenure"].mean()), 1)
    kpis["revenue_at_risk"] = kpis["churned_monthly_revenue"]

    churn_split = [
        {"name": "Retained", "value": kpis["retained_customers"], "pct": round(100 - kpis["churn_rate_pct"], 2)},
        {"name": "Churned", "value": kpis["churned_customers"], "pct": kpis["churn_rate_pct"]},
    ]

    charge_dist = _breakdown(
        df,
        "MonthlyChargeGroup",
        order=["Low (<$35)", "Medium ($35-$70)", "High ($70-$95)", "Premium (>$95)"],
    )

    priority = build_priority_matrix(df).head(6).to_dict(orient="records")

    return {
        "kpis": kpis,
        "churn_split": churn_split,
        "by_contract": _breakdown(df, "Contract", order=["Month-to-month", "One year", "Two year"]),
        "by_tenure": _breakdown(
            df,
            "TenureGroup",
            order=["New (0-12m)", "Medium-Term (13-36m)", "Long-Term (37-72m)"],
        ),
        "by_internet": _breakdown(df, "InternetService"),
        "by_payment": _breakdown(df, "PaymentMethod"),
        "monthly_charge_distribution": charge_dist,
        "high_risk_segments": priority,
    }


def get_churn_analytics() -> Dict[str, Any]:
    """Return statistical tests, numerical comparisons, and dynamically computed insights."""
    df = get_scored_dataset()
    chi_df = run_chi_square_tests(df)
    num_df = run_numerical_comparisons(df)

    # Dynamic plain-English insights computed directly from dataset
    contract_rates = df.groupby("Contract")["ChurnFlag"].mean() * 100
    mtm_rate = float(contract_rates.get("Month-to-month", 0.0))
    two_yr_rate = float(contract_rates.get("Two year", 0.0))

    tenure_rates = df.groupby("TenureGroup", observed=False)["ChurnFlag"].mean() * 100
    new_rate = float(tenure_rates.get("New (0-12m)", 0.0))
    long_rate = float(tenure_rates.get("Long-Term (37-72m)", 0.0))

    fiber_rate = float(df.loc[df["InternetService"] == "Fiber optic", "ChurnFlag"].mean() * 100)
    dsl_rate = float(df.loc[df["InternetService"] == "DSL", "ChurnFlag"].mean() * 100)

    no_tech_rate = float(df.loc[df["TechSupport"] == "No", "ChurnFlag"].mean() * 100)
    yes_tech_rate = float(df.loc[df["TechSupport"] == "Yes", "ChurnFlag"].mean() * 100)

    insights = [
        f"Month-to-month customers exhibit {mtm_rate:.1f}% churn compared to {two_yr_rate:.1f}% on two-year contracts.",
        f"New customers (0–12 months) churn at {new_rate:.1f}%, whereas long-term customers (37–72 months) churn at {long_rate:.1f}%.",
        f"Fiber-optic subscribers show a {fiber_rate:.1f}% churn rate versus {dsl_rate:.1f}% for DSL subscribers.",
        f"Internet customers without Tech Support churn at {no_tech_rate:.1f}% compared to {yes_tech_rate:.1f}% with Tech Support.",
    ]

    return {
        "chi_square_tests": chi_df.to_dict(orient="records"),
        "numerical_comparisons": num_df.to_dict(orient="records"),
        "insights": insights,
    }


def get_segments_data() -> Dict[str, Any]:
    """Return ranked segment table and Contract x Tenure priority matrix."""
    df = get_scored_dataset()
    segments = build_all_segments(df)
    matrix = build_priority_matrix(df)
    return {
        "segments": segments.to_dict(orient="records"),
        "priority_matrix": matrix.to_dict(orient="records"),
    }


def get_revenue_analytics() -> Dict[str, Any]:
    """Return headline revenue KPIs and revenue exposure breakdown."""
    df = get_scored_dataset()
    kpis = compute_revenue_kpis(df)
    exposure = build_revenue_exposure_table(df)
    return {
        "kpis": kpis,
        "exposure_by_segment": exposure.to_dict(orient="records"),
    }


def query_customers(
    search: Optional[str] = None,
    contract: Optional[str] = None,
    risk_category: Optional[str] = None,
    churn_status: Optional[str] = None,
    sort_by: str = "PredictedProbability",
    sort_dir: str = "desc",
    page: int = 1,
    page_size: int = 20,
) -> Dict[str, Any]:
    """Search, filter, sort, and paginate the scored customer table."""
    df = get_scored_dataset()

    if search:
        df = df[df["customerID"].str.contains(search, case=False, na=False)]
    if contract and contract != "All":
        df = df[df["Contract"] == contract]
    if risk_category and risk_category != "All":
        df = df[df["PredictedRiskCategory"] == risk_category]
    if churn_status and churn_status != "All":
        df = df[df["Churn"] == churn_status]

    allowed_sort = {
        "customerID", "Contract", "tenure", "MonthlyCharges",
        "TotalCharges", "Churn", "PredictedProbability",
    }
    col = sort_by if sort_by in allowed_sort else "PredictedProbability"
    ascending = sort_dir.lower() == "asc"
    df = df.sort_values(col, ascending=ascending, na_position="last")

    total = int(len(df))
    start = max(0, (page - 1) * page_size)
    end = start + page_size
    page_df = df.iloc[start:end]

    items = []
    for _, r in page_df.iterrows():
        items.append({
            "customerID": r["customerID"],
            "Contract": r["Contract"],
            "tenure": int(r["tenure"]),
            "MonthlyCharges": round(float(r["MonthlyCharges"]), 2),
            "TotalCharges": round(float(r["TotalCharges"]), 2) if pd.notna(r["TotalCharges"]) else 0.0,
            "Churn": r["Churn"],
            "PredictedProbability": float(r["PredictedProbability"]),
            "PredictedRiskPct": float(r["PredictedRiskPct"]),
            "PredictedRiskCategory": r["PredictedRiskCategory"],
            "InternetService": r["InternetService"],
            "PaymentMethod": r["PaymentMethod"],
        })

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, (total + page_size - 1) // page_size),
        "items": items,
    }


def get_customer_detail(customer_id: str) -> Optional[Dict[str, Any]]:
    """Return full profile for a single customer by customerID."""
    df = get_scored_dataset()
    match = df[df["customerID"] == customer_id]
    if match.empty:
        return None
    row = match.iloc[0].to_dict()
    for k, v in row.items():
        if pd.isna(v):
            row[k] = None
        elif hasattr(v, "item"):
            row[k] = v.item()
    row["TenureGroup"] = str(row["TenureGroup"])
    row["MonthlyChargeGroup"] = str(row["MonthlyChargeGroup"])
    return row


@lru_cache(maxsize=1)
def get_model_performance_data() -> Dict[str, Any]:
    """Return verified notebook model comparison metrics plus live test-split curves."""
    verified_models = [
        {
            "model": "Tuned Random Forest (Selected)",
            "cv_f1": 0.6339,
            "accuracy": 0.7566,
            "precision": 0.5288,
            "recall": 0.7620,
            "f1_score": 0.6243,
            "roc_auc": 0.8388,
            "log_loss": 0.4776,
            "selected": True,
        },
        {
            "model": "Tuned Logistic Regression",
            "cv_f1": 0.6295,
            "accuracy": 0.7424,
            "precision": 0.5095,
            "recall": 0.7861,
            "f1_score": 0.6183,
            "roc_auc": 0.8409,
            "log_loss": 0.4975,
            "selected": False,
        },
        {
            "model": "SMOTE Logistic Regression",
            "cv_f1": None,
            "accuracy": 0.7374,
            "precision": 0.5034,
            "recall": 0.7941,
            "f1_score": 0.6162,
            "roc_auc": 0.8400,
            "log_loss": 0.4940,
            "selected": False,
        },
        {
            "model": "Balanced Logistic Regression",
            "cv_f1": None,
            "accuracy": 0.7381,
            "precision": 0.5043,
            "recall": 0.7834,
            "f1_score": 0.6136,
            "roc_auc": 0.8413,
            "log_loss": 0.4969,
            "selected": False,
        },
        {
            "model": "Baseline Logistic Regression",
            "cv_f1": None,
            "accuracy": 0.8055,
            "precision": 0.6572,
            "recall": 0.5588,
            "f1_score": 0.6040,
            "roc_auc": 0.8419,
            "log_loss": 0.4205,
            "selected": False,
        },
        {
            "model": "Tuned Gradient Boosting",
            "cv_f1": 0.5902,
            "accuracy": 0.8062,
            "precision": 0.6735,
            "recall": 0.5241,
            "f1_score": 0.5895,
            "roc_auc": 0.8434,
            "log_loss": 0.4178,
            "selected": False,
        },
    ]

    # Compute confusion matrix, ROC curve, PR curve on exact notebook 80/20 stratified test split
    df = get_scored_dataset()
    X = df[FEATURE_COLUMNS]
    y = df["ChurnFlag"]
    _, X_test, _, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)

    pipe = get_model_pipeline()
    y_pred = pipe.predict(X_test)
    y_proba = pipe.predict_proba(X_test)[:, 1]

    tn, fp, fn, tp = confusion_matrix(y_test, y_pred).ravel()

    fpr, tpr, _ = roc_curve(y_test, y_proba)
    step_roc = max(1, len(fpr) // 40)
    roc_points = [
        {"fpr": round(float(f), 3), "tpr": round(float(t), 3)}
        for f, t in zip(fpr[::step_roc], tpr[::step_roc])
    ]
    if roc_points[-1]["fpr"] != 1.0:
        roc_points.append({"fpr": 1.0, "tpr": 1.0})

    prec, rec, _ = precision_recall_curve(y_test, y_proba)
    step_pr = max(1, len(prec) // 40)
    pr_points = [
        {"recall": round(float(r), 3), "precision": round(float(p), 3)}
        for p, r in zip(prec[::step_pr], rec[::step_pr])
    ]

    feature_names = pipe.named_steps["preprocessor"].get_feature_names_out()
    importances = pipe.named_steps["classifier"].feature_importances_
    fi_df = (
        pd.DataFrame({"feature": feature_names, "importance": importances})
        .sort_values("importance", ascending=False)
        .head(12)
    )
    fi_list = [
        {
            "feature": str(r["feature"]).replace("num__", "").replace("cat__", ""),
            "importance": round(float(r["importance"]), 4),
        }
        for _, r in fi_df.iterrows()
    ]

    return {
        "models": verified_models,
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
        "roc_curve": roc_points,
        "pr_curve": pr_points,
        "feature_importance": fi_list,
        "selection_rationale": (
            "Tuned Random Forest is selected because it achieves the highest cross-validated F1 (0.6339) "
            "and highest test F1 (0.6243) with 76.20% recall and well-calibrated probabilities. "
            "While Tuned Gradient Boosting has slightly higher accuracy (0.8062) and ROC-AUC (0.8434), "
            "its recall drops to 52.41%, missing nearly half of actual churners."
        ),
    }
