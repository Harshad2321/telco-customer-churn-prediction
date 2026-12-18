"""Data loading, cleaning, and feature-bucketing utilities for Telco Customer Churn."""

from pathlib import Path
from typing import Any, Dict, Optional

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_PATH = PROJECT_ROOT / "data" / "WA_Fn-UseC_-Telco-Customer-Churn.csv"


def load_raw_data(filepath: Optional[Path] = None) -> pd.DataFrame:
    """Load the raw IBM Telco Customer Churn CSV dataset."""
    path = Path(filepath) if filepath is not None else DEFAULT_DATA_PATH
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found at: {path}")
    return pd.read_csv(path)


def clean_telco_data(df: pd.DataFrame, impute_total_charges: bool = False) -> pd.DataFrame:
    """Clean raw Telco data and add standardized analytical helper columns.

    Parameters
    ----------
    df : pd.DataFrame
        Raw dataframe loaded from WA_Fn-UseC_-Telco-Customer-Churn.csv.
    impute_total_charges : bool, default False
        If True, fills missing TotalCharges (tenure == 0) with 0.0 for
        aggregated billing calculations. Keep False when passing to the ML
        pipeline so SimpleImputer handles missingness without leakage.
    """
    cleaned = df.copy()

    # Strip accidental whitespace in object/string columns
    obj_cols = cleaned.select_dtypes(include=["object", "string"]).columns
    for col in obj_cols:
        cleaned[col] = cleaned[col].astype(str).str.strip()

    # Convert TotalCharges from string/object to float (11 blank rows become NaN)
    cleaned["TotalCharges"] = pd.to_numeric(cleaned["TotalCharges"], errors="coerce")
    if impute_total_charges:
        cleaned["TotalCharges"] = cleaned["TotalCharges"].fillna(0.0)

    # Standardized binary and readable labels for analytics & Power BI
    cleaned["ChurnFlag"] = cleaned["Churn"].map({"Yes": 1, "No": 0}).astype(int)
    cleaned["SeniorCitizenLabel"] = cleaned["SeniorCitizen"].map({1: "Yes", 0: "No"})

    # Business-aligned tenure groups: New, Medium-Term, Long-Term
    cleaned["TenureGroup"] = pd.cut(
        cleaned["tenure"],
        bins=[-1, 12, 36, 72],
        labels=["New (0-12m)", "Medium-Term (13-36m)", "Long-Term (37-72m)"],
    )

    # Monthly charge tiers aligned with observed bimodal pricing structure
    cleaned["MonthlyChargeGroup"] = pd.cut(
        cleaned["MonthlyCharges"],
        bins=[0, 35, 70, 95, 150],
        labels=["Low (<$35)", "Medium ($35-$70)", "High ($70-$95)", "Premium (>$95)"],
    )

    # Realized average monthly charge (safe against tenure == 0)
    cleaned["AvgMonthlyCharge"] = cleaned["TotalCharges"] / cleaned["tenure"].replace(0, np.nan)

    return cleaned


def get_dataset_overview(df: pd.DataFrame) -> Dict[str, Any]:
    """Return a structured overview of dataset shape, quality, and target balance."""
    missing = df.isnull().sum()
    missing = missing[missing > 0].to_dict()

    target_counts = df["Churn"].value_counts().to_dict()
    target_pct = (df["Churn"].value_counts(normalize=True) * 100).round(2).to_dict()

    return {
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "duplicate_rows": int(df.duplicated().sum()),
        "missing_values": missing,
        "dtypes": df.dtypes.astype(str).to_dict(),
        "unique_counts": df.nunique().to_dict(),
        "target_counts": target_counts,
        "target_pct": target_pct,
        "numeric_summary": df.select_dtypes(include=[np.number]).describe().round(2),
    }


if __name__ == "__main__":
    raw = load_raw_data()
    cleaned = clean_telco_data(raw)
    overview = get_dataset_overview(cleaned)
    print(f"Dataset shape: {overview['rows']} rows x {overview['columns']} columns")
    print(f"Duplicate rows: {overview['duplicate_rows']}")
    print(f"Missing values: {overview['missing_values']}")
    print(f"Target distribution (%): {overview['target_pct']}")
