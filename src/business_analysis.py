"""Business, revenue-exposure analysis, and Power BI dataset export utilities."""

from pathlib import Path
from typing import Any, Dict, Optional

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from src.data_cleaning import PROJECT_ROOT, clean_telco_data, load_raw_data
from src.segmentation import build_all_segments, compute_segment_summary

OUTPUTS_DIR = PROJECT_ROOT / "outputs"
CHARTS_DIR = OUTPUTS_DIR / "charts"
DASHBOARD_DIR = OUTPUTS_DIR / "dashboard_data"


def compute_revenue_kpis(df: pd.DataFrame) -> Dict[str, Any]:
    """Calculate headline customer and monthly revenue KPIs."""
    total_customers = int(len(df))
    churned_mask = df["ChurnFlag"] == 1
    churned_customers = int(churned_mask.sum())
    retained_customers = int((~churned_mask).sum())

    total_monthly_rev = float(df["MonthlyCharges"].sum())
    churned_monthly_rev = float(df.loc[churned_mask, "MonthlyCharges"].sum())
    retained_monthly_rev = float(df.loc[~churned_mask, "MonthlyCharges"].sum())

    return {
        "total_customers": total_customers,
        "churned_customers": churned_customers,
        "retained_customers": retained_customers,
        "churn_rate_pct": round(churned_customers / total_customers * 100, 2),
        "total_monthly_revenue": round(total_monthly_rev, 2),
        "churned_monthly_revenue": round(churned_monthly_rev, 2),
        "retained_monthly_revenue": round(retained_monthly_rev, 2),
        "churned_revenue_share_pct": round(churned_monthly_rev / total_monthly_rev * 100, 2),
        "overall_arpu": round(float(df["MonthlyCharges"].mean()), 2),
        "churned_arpu": round(float(df.loc[churned_mask, "MonthlyCharges"].mean()), 2),
        "retained_arpu": round(float(df.loc[~churned_mask, "MonthlyCharges"].mean()), 2),
    }


def build_revenue_exposure_table(df: pd.DataFrame) -> pd.DataFrame:
    """Summarize monthly revenue exposure across Contract, TenureGroup, and InternetService."""
    frames = [
        compute_segment_summary(df, "Contract", "Contract Type"),
        compute_segment_summary(df, "TenureGroup", "Tenure Group"),
        compute_segment_summary(df, "InternetService", "Internet Service"),
        compute_segment_summary(df, "PaymentMethod", "Payment Method"),
    ]
    return pd.concat(frames, ignore_index=True)


def generate_revenue_chart(df: pd.DataFrame, output_dir: Optional[Path] = None) -> Path:
    """Generate a 3-panel chart showing monthly revenue associated with churned customers."""
    sns.set_theme(style="whitegrid", context="notebook")
    out_dir = Path(output_dir) if output_dir is not None else CHARTS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    fig, axes = plt.subplots(1, 3, figsize=(16, 5))
    dims = [
        ("Contract", "By Contract Type"),
        ("TenureGroup", "By Tenure Group"),
        ("InternetService", "By Internet Service"),
    ]
    for ax, (col, title) in zip(axes, dims):
        seg = compute_segment_summary(df, col).sort_values("ChurnedMonthlyRevenue", ascending=True)
        bars = ax.barh(seg["SegmentValue"].astype(str), seg["ChurnedMonthlyRevenue"], color="#2b6cb0", alpha=0.88)
        ax.set_title(title, fontweight="bold")
        ax.set_xlabel("Churned Monthly Revenue ($)")
        ax.set_xlim(0, seg["ChurnedMonthlyRevenue"].max() * 1.25)
        for bar, (_, row) in zip(bars, seg.iterrows()):
            ax.text(
                bar.get_width() + seg["ChurnedMonthlyRevenue"].max() * 0.02,
                bar.get_y() + bar.get_height() / 2,
                f"${row['ChurnedMonthlyRevenue']:,.0f} ({row['ChurnedRevSharePct']:.1f}%)",
                va="center",
                fontsize=8.5,
            )

    fig.suptitle(
        "Monthly Revenue Associated with Churned Customers (Revenue Exposure)",
        fontsize=14,
        fontweight="bold",
        y=1.02,
    )
    fig.tight_layout()
    out_path = out_dir / "revenue_exposure_breakdown.png"
    fig.savefig(out_path, bbox_inches="tight", dpi=200)
    plt.close(fig)
    return out_path


def export_powerbi_datasets(df: pd.DataFrame, output_dir: Optional[Path] = None) -> list[Path]:
    """Export clean, dashboard-ready CSV datasets for Power BI."""
    dash_dir = Path(output_dir) if output_dir is not None else DASHBOARD_DIR
    dash_dir.mkdir(parents=True, exist_ok=True)

    # 1. Customer-level master dataset
    master_cols = [
        "customerID", "gender", "SeniorCitizenLabel", "Partner", "Dependents",
        "tenure", "TenureGroup", "PhoneService", "MultipleLines", "InternetService",
        "OnlineSecurity", "OnlineBackup", "DeviceProtection", "TechSupport",
        "StreamingTV", "StreamingMovies", "Contract", "PaperlessBilling",
        "PaymentMethod", "MonthlyCharges", "MonthlyChargeGroup", "TotalCharges",
        "AvgMonthlyCharge", "Churn", "ChurnFlag",
    ]
    master_df = df[master_cols].copy()
    master_df["TotalCharges"] = master_df["TotalCharges"].fillna(0.0)
    master_df["AvgMonthlyCharge"] = master_df["AvgMonthlyCharge"].round(2).fillna(0.0)

    # 2. Summary tables
    all_segments = build_all_segments(df)
    contract_summary = compute_segment_summary(df, "Contract", "Contract Type")
    tenure_summary = compute_segment_summary(df, "TenureGroup", "Tenure Group")
    revenue_exposure = build_revenue_exposure_table(df)

    service_frames = [
        compute_segment_summary(df, col, label)
        for col, label in [
            ("InternetService", "Internet Service"),
            ("OnlineSecurity", "Online Security"),
            ("TechSupport", "Tech Support"),
            ("PhoneService", "Phone Service"),
            ("StreamingTV", "Streaming TV"),
            ("StreamingMovies", "Streaming Movies"),
        ]
    ]
    service_summary = pd.concat(service_frames, ignore_index=True)

    outputs = {
        "customer_churn_master.csv": master_df,
        "churn_segment_summary.csv": all_segments,
        "contract_churn_summary.csv": contract_summary,
        "tenure_churn_summary.csv": tenure_summary,
        "revenue_exposure_summary.csv": revenue_exposure,
        "service_churn_summary.csv": service_summary,
    }

    saved = []
    for filename, table in outputs.items():
        path = dash_dir / filename
        table.to_csv(path, index=False)
        saved.append(path)
    return saved


def run_business_analysis(save_outputs: bool = True) -> tuple[Dict[str, Any], pd.DataFrame]:
    """Run revenue analysis, generate charts, and export Power BI CSVs."""
    df = clean_telco_data(load_raw_data())
    kpis = compute_revenue_kpis(df)
    rev_table = build_revenue_exposure_table(df)

    if save_outputs:
        OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
        rev_table.to_csv(OUTPUTS_DIR / "revenue_analysis.csv", index=False)
        generate_revenue_chart(df)
        export_powerbi_datasets(df)

    return kpis, rev_table


if __name__ == "__main__":
    kpis, rev_df = run_business_analysis(save_outputs=True)
    print("=== Headline Revenue & Churn KPIs ===")
    for k, v in kpis.items():
        print(f"  {k:<28}: {v}")
    print(f"\nSaved revenue_analysis.csv, revenue_exposure_breakdown.png, and 6 Power BI CSVs in {DASHBOARD_DIR}")
