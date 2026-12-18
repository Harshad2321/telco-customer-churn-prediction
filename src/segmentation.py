"""Customer segmentation and churn-risk ranking utilities."""

from pathlib import Path
from typing import Optional

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from src.data_cleaning import PROJECT_ROOT, clean_telco_data, load_raw_data

OUTPUTS_DIR = PROJECT_ROOT / "outputs"
CHARTS_DIR = OUTPUTS_DIR / "charts"


def compute_segment_summary(df: pd.DataFrame, group_col: str, dimension_name: Optional[str] = None) -> pd.DataFrame:
    """Compute customer volume, churn rate, and monthly revenue exposure for a segment column."""
    total_customers = len(df)
    total_churned_rev = df.loc[df["ChurnFlag"] == 1, "MonthlyCharges"].sum()

    grouped = (
        df.groupby(group_col, observed=False)
        .agg(
            CustomerCount=("customerID", "count"),
            ChurnedCustomers=("ChurnFlag", "sum"),
            RetainedCustomers=("ChurnFlag", lambda s: int((s == 0).sum())),
            ChurnRatePct=("ChurnFlag", lambda s: round(float(s.mean() * 100), 2)),
            AvgMonthlyCharges=("MonthlyCharges", lambda s: round(float(s.mean()), 2)),
            TotalMonthlyRevenue=("MonthlyCharges", lambda s: round(float(s.sum()), 2)),
            ChurnedMonthlyRevenue=(
                "MonthlyCharges",
                lambda s: round(float(s[df.loc[s.index, "ChurnFlag"] == 1].sum()), 2),
            ),
        )
        .reset_index()
        .rename(columns={group_col: "SegmentValue"})
    )

    grouped.insert(0, "Dimension", dimension_name or group_col)
    grouped["CustomerSharePct"] = (grouped["CustomerCount"] / total_customers * 100).round(2)
    grouped["ChurnedRevSharePct"] = (
        (grouped["ChurnedMonthlyRevenue"] / total_churned_rev * 100).round(2)
        if total_churned_rev > 0
        else 0.0
    )
    grouped["VolumeTier"] = grouped["CustomerSharePct"].apply(
        lambda pct: "Low Volume (<5%)" if pct < 5.0 else ("Medium Volume (5-20%)" if pct < 20.0 else "High Volume (>=20%)")
    )
    return grouped.sort_values("ChurnedMonthlyRevenue", ascending=False).reset_index(drop=True)


def build_all_segments(df: pd.DataFrame) -> pd.DataFrame:
    """Build ranked segment summaries across all key analytical dimensions."""
    dimensions = [
        ("TenureGroup", "Tenure Group"),
        ("Contract", "Contract Type"),
        ("MonthlyChargeGroup", "Monthly Charge Tier"),
        ("InternetService", "Internet Service"),
        ("PaymentMethod", "Payment Method"),
        ("TechSupport", "Tech Support"),
        ("OnlineSecurity", "Online Security"),
    ]
    frames = [compute_segment_summary(df, col, label) for col, label in dimensions]
    combined = pd.concat(frames, ignore_index=True)
    return combined


def build_priority_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Create a multi-dimensional Contract x TenureGroup segment table for retention targeting."""
    total_churned_rev = df.loc[df["ChurnFlag"] == 1, "MonthlyCharges"].sum()
    matrix = (
        df.groupby(["Contract", "TenureGroup"], observed=False)
        .agg(
            CustomerCount=("customerID", "count"),
            ChurnedCustomers=("ChurnFlag", "sum"),
            ChurnRatePct=("ChurnFlag", lambda s: round(float(s.mean() * 100), 2)),
            AvgMonthlyCharges=("MonthlyCharges", lambda s: round(float(s.mean()), 2)),
            ChurnedMonthlyRevenue=(
                "MonthlyCharges",
                lambda s: round(float(s[df.loc[s.index, "ChurnFlag"] == 1].sum()), 2),
            ),
        )
        .reset_index()
    )
    matrix["CustomerSharePct"] = (matrix["CustomerCount"] / len(df) * 100).round(2)
    matrix["ChurnedRevSharePct"] = (matrix["ChurnedMonthlyRevenue"] / total_churned_rev * 100).round(2)
    return matrix.sort_values("ChurnedMonthlyRevenue", ascending=False).reset_index(drop=True)


def generate_segmentation_chart(df: pd.DataFrame, output_dir: Optional[Path] = None) -> Path:
    """Save a 2-panel visualization of Contract x Tenure churn rate and monthly revenue exposure."""
    sns.set_theme(style="whitegrid", context="notebook")
    out_dir = Path(output_dir) if output_dir is not None else CHARTS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    matrix = build_priority_matrix(df)
    pivot_rate = matrix.pivot(index="Contract", columns="TenureGroup", values="ChurnRatePct").loc[
        ["Month-to-month", "One year", "Two year"],
        ["New (0-12m)", "Medium-Term (13-36m)", "Long-Term (37-72m)"],
    ]
    pivot_rev = matrix.pivot(index="Contract", columns="TenureGroup", values="ChurnedMonthlyRevenue").loc[
        ["Month-to-month", "One year", "Two year"],
        ["New (0-12m)", "Medium-Term (13-36m)", "Long-Term (37-72m)"],
    ]

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.2))
    sns.heatmap(pivot_rate, annot=True, fmt=".1f", cmap="YlOrRd", ax=axes[0], cbar_kws={"label": "Churn Rate (%)"})
    axes[0].set_title("Churn Rate (%) by Contract & Tenure")
    axes[0].set_xlabel("Tenure Group")
    axes[0].set_ylabel("Contract Type")

    sns.heatmap(pivot_rev, annot=True, fmt=",.0f", cmap="Blues", ax=axes[1], cbar_kws={"label": "Monthly Revenue ($)"})
    axes[1].set_title("Monthly Revenue Associated with Churned Customers ($)")
    axes[1].set_xlabel("Tenure Group")
    axes[1].set_ylabel("")

    fig.suptitle("Customer Segmentation: Churn Risk vs. Monthly Revenue Exposure", fontsize=14, fontweight="bold", y=1.02)
    fig.tight_layout()
    out_path = out_dir / "customer_segmentation_matrix.png"
    fig.savefig(out_path, bbox_inches="tight", dpi=200)
    plt.close(fig)
    return out_path


def run_segmentation(save_outputs: bool = True) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run full segmentation pipeline and optionally save outputs."""
    df = clean_telco_data(load_raw_data())
    segments_df = build_all_segments(df)
    matrix_df = build_priority_matrix(df)

    if save_outputs:
        OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
        segments_df.to_csv(OUTPUTS_DIR / "churn_segments.csv", index=False)
        generate_segmentation_chart(df)

    return segments_df, matrix_df


if __name__ == "__main__":
    segments, matrix = run_segmentation(save_outputs=True)
    print("=== Top 10 Segments by Churned Monthly Revenue ===")
    print(
        segments[["Dimension", "SegmentValue", "CustomerCount", "ChurnedCustomers", "ChurnRatePct", "ChurnedMonthlyRevenue", "VolumeTier"]]
        .head(10)
        .to_string(index=False)
    )
    print("\n=== Contract x Tenure Priority Matrix ===")
    print(matrix.to_string(index=False))
