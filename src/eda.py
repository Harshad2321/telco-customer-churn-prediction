"""Exploratory Data Analysis, statistical testing, and chart generation."""

from pathlib import Path
from typing import Optional

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy.stats import chi2_contingency, mannwhitneyu

from src.data_cleaning import PROJECT_ROOT, clean_telco_data, load_raw_data

CHARTS_DIR = PROJECT_ROOT / "outputs" / "charts"

PALETTE = {"No": "#2b6cb0", "Yes": "#e53e3e"}
ACCENT_BLUE = "#2b6cb0"
ACCENT_RED = "#e53e3e"
NEUTRAL_GRAY = "#718096"


def _set_style() -> None:
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams.update({
        "figure.dpi": 150,
        "savefig.dpi": 200,
        "axes.titlesize": 12,
        "axes.titleweight": "bold",
        "axes.labelsize": 10,
    })


def run_chi_square_tests(df: pd.DataFrame) -> pd.DataFrame:
    """Run Chi-Square tests of independence and compute Cramér's V effect size."""
    cat_cols = [
        "gender", "SeniorCitizenLabel", "Partner", "Dependents",
        "PhoneService", "MultipleLines", "InternetService",
        "OnlineSecurity", "OnlineBackup", "DeviceProtection",
        "TechSupport", "StreamingTV", "StreamingMovies",
        "Contract", "PaperlessBilling", "PaymentMethod",
    ]
    rows = []
    n = len(df)
    for col in cat_cols:
        table = pd.crosstab(df[col], df["Churn"])
        chi2, p_val, dof, _ = chi2_contingency(table, correction=True)
        min_dim = min(table.shape) - 1
        cramers_v = np.sqrt(chi2 / (n * min_dim)) if min_dim > 0 else 0.0
        rows.append({
            "Feature": col if col != "SeniorCitizenLabel" else "SeniorCitizen",
            "Chi2": round(float(chi2), 2),
            "DoF": int(dof),
            "p_value": float(p_val),
            "Significant_0.05": bool(p_val < 0.05),
            "Cramers_V": round(float(cramers_v), 4),
        })
    return pd.DataFrame(rows).sort_values("Cramers_V", ascending=False).reset_index(drop=True)


def run_numerical_comparisons(df: pd.DataFrame) -> pd.DataFrame:
    """Compare numeric features between Churned and Retained customers (Mann-Whitney U + Cohen's d)."""
    num_cols = ["tenure", "MonthlyCharges", "TotalCharges"]
    rows = []
    churned = df[df["Churn"] == "Yes"]
    retained = df[df["Churn"] == "No"]

    for col in num_cols:
        x1 = churned[col].dropna()
        x0 = retained[col].dropna()
        u_stat, p_val = mannwhitneyu(x1, x0, alternative="two-sided")

        # Rank-biserial correlation from U statistic
        n1, n0 = len(x1), len(x0)
        rank_biserial = (2 * u_stat / (n1 * n0)) - 1

        # Pooled Cohen's d
        pooled_std = np.sqrt(((n1 - 1) * x1.var(ddof=1) + (n0 - 1) * x0.var(ddof=1)) / (n1 + n0 - 2))
        cohens_d = (x1.mean() - x0.mean()) / pooled_std if pooled_std > 0 else 0.0

        rows.append({
            "Feature": col,
            "Churned_Mean": round(float(x1.mean()), 2),
            "Retained_Mean": round(float(x0.mean()), 2),
            "Churned_Median": round(float(x1.median()), 2),
            "Retained_Median": round(float(x0.median()), 2),
            "MannWhitney_p": float(p_val),
            "Cohens_d": round(float(cohens_d), 3),
            "Rank_Biserial_r": round(float(rank_biserial), 3),
        })
    return pd.DataFrame(rows)


def _plot_churn_rate_bar(df: pd.DataFrame, col: str, ax: plt.Axes, title: str, order=None) -> None:
    """Plot churn rate (%) per category with an overall average reference line."""
    overall_rate = df["ChurnFlag"].mean() * 100
    summary = (
        df.groupby(col, observed=False)["ChurnFlag"]
        .agg(["mean", "count"])
        .reset_index()
    )
    summary["churn_pct"] = summary["mean"] * 100
    if order is not None:
        summary[col] = pd.Categorical(summary[col], categories=order, ordered=True)
        summary = summary.sort_values(col)
    else:
        summary = summary.sort_values("churn_pct", ascending=False)

    bars = ax.bar(summary[col].astype(str), summary["churn_pct"], color=ACCENT_BLUE, alpha=0.88)
    ax.axhline(overall_rate, color=ACCENT_RED, linestyle="--", linewidth=1.2, label=f"Overall ({overall_rate:.1f}%)")
    ax.set_title(title)
    ax.set_ylabel("Churn Rate (%)")
    ax.set_ylim(0, max(summary["churn_pct"].max() * 1.22, overall_rate * 1.3))
    ax.tick_params(axis="x", rotation=20)
    ax.legend(loc="upper right", fontsize=8)

    for bar, (_, row) in zip(bars, summary.iterrows()):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 1.0,
            f"{row['churn_pct']:.1f}%\n(n={int(row['count'])})",
            ha="center",
            va="bottom",
            fontsize=8,
        )


def generate_eda_charts(df: pd.DataFrame, output_dir: Optional[Path] = None) -> list[Path]:
    """Generate and save core EDA visualizations to outputs/charts/."""
    _set_style()
    out_dir = Path(output_dir) if output_dir is not None else CHARTS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    saved_paths: list[Path] = []

    # 1. Demographics churn rates
    fig, axes = plt.subplots(2, 2, figsize=(13, 9))
    _plot_churn_rate_bar(df, "gender", axes[0, 0], "Churn Rate by Gender")
    _plot_churn_rate_bar(df, "SeniorCitizenLabel", axes[0, 1], "Churn Rate by Senior Citizen Status")
    _plot_churn_rate_bar(df, "Partner", axes[1, 0], "Churn Rate by Partner Status")
    _plot_churn_rate_bar(df, "Dependents", axes[1, 1], "Churn Rate by Dependents Status")
    fig.suptitle("Customer Demographics vs. Churn Rate", fontsize=14, fontweight="bold", y=1.01)
    fig.tight_layout()
    p1 = out_dir / "churn_demographics.png"
    fig.savefig(p1, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(p1)

    # 2. Account & Contract analysis
    fig, axes = plt.subplots(2, 2, figsize=(14, 9.5))
    _plot_churn_rate_bar(
        df, "Contract", axes[0, 0], "Churn Rate by Contract Type",
        order=["Month-to-month", "One year", "Two year"],
    )
    _plot_churn_rate_bar(
        df, "TenureGroup", axes[0, 1], "Churn Rate by Tenure Group",
        order=["New (0-12m)", "Medium-Term (13-36m)", "Long-Term (37-72m)"],
    )
    _plot_churn_rate_bar(df, "PaymentMethod", axes[1, 0], "Churn Rate by Payment Method")
    _plot_churn_rate_bar(df, "PaperlessBilling", axes[1, 1], "Churn Rate by Paperless Billing")
    fig.suptitle("Account Characteristics vs. Churn Rate", fontsize=14, fontweight="bold", y=1.01)
    fig.tight_layout()
    p2 = out_dir / "churn_account_analysis.png"
    fig.savefig(p2, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(p2)

    # 3. Service analysis
    fig, axes = plt.subplots(2, 2, figsize=(14, 9.5))
    _plot_churn_rate_bar(df, "InternetService", axes[0, 0], "Churn Rate by Internet Service")
    _plot_churn_rate_bar(df, "OnlineSecurity", axes[0, 1], "Churn Rate by Online Security")
    _plot_churn_rate_bar(df, "TechSupport", axes[1, 0], "Churn Rate by Tech Support")
    _plot_churn_rate_bar(df, "PhoneService", axes[1, 1], "Churn Rate by Phone Service")
    fig.suptitle("Service Subscriptions vs. Churn Rate", fontsize=14, fontweight="bold", y=1.01)
    fig.tight_layout()
    p3 = out_dir / "churn_service_analysis.png"
    fig.savefig(p3, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(p3)

    # 4. Financial analysis
    fig, axes = plt.subplots(1, 3, figsize=(16, 5))
    sns.boxplot(data=df, x="Churn", y="MonthlyCharges", hue="Churn", palette=PALETTE, legend=False, ax=axes[0])
    axes[0].set_title("Monthly Charges by Churn")
    axes[0].set_ylabel("Monthly Charges ($)")

    sns.boxplot(data=df, x="Churn", y="tenure", hue="Churn", palette=PALETTE, legend=False, ax=axes[1])
    axes[1].set_title("Customer Tenure by Churn")
    axes[1].set_ylabel("Tenure (Months)")

    _plot_churn_rate_bar(
        df, "MonthlyChargeGroup", axes[2], "Churn Rate by Monthly Charge Tier",
        order=["Low (<$35)", "Medium ($35-$70)", "High ($70-$95)", "Premium (>$95)"],
    )
    fig.suptitle("Financial & Tenure Patterns by Churn Status", fontsize=14, fontweight="bold", y=1.02)
    fig.tight_layout()
    p4 = out_dir / "churn_financial_analysis.png"
    fig.savefig(p4, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(p4)

    # 5. Effect size (Cramér's V) + Numeric correlation heatmap
    chi_df = run_chi_square_tests(df).head(10).sort_values("Cramers_V", ascending=True)
    corr_df = df[["SeniorCitizen", "tenure", "MonthlyCharges", "TotalCharges", "ChurnFlag"]].rename(
        columns={"ChurnFlag": "Churn"}
    ).corr()

    fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))
    axes[0].barh(chi_df["Feature"], chi_df["Cramers_V"], color=ACCENT_BLUE, alpha=0.88)
    axes[0].set_title("Top 10 Categorical Associations (Cramér's V)")
    axes[0].set_xlabel("Cramér's V Effect Size")

    sns.heatmap(corr_df, annot=True, fmt=".2f", cmap="coolwarm", center=0, ax=axes[1])
    axes[1].set_title("Numeric Correlation Matrix")
    fig.tight_layout()
    p5 = out_dir / "statistical_associations.png"
    fig.savefig(p5, bbox_inches="tight")
    plt.close(fig)
    saved_paths.append(p5)

    return saved_paths


if __name__ == "__main__":
    raw = load_raw_data()
    cleaned = clean_telco_data(raw)
    chi_results = run_chi_square_tests(cleaned)
    num_results = run_numerical_comparisons(cleaned)
    charts = generate_eda_charts(cleaned)
    print("=== Chi-Square & Cramér's V ===")
    print(chi_results.to_string(index=False))
    print("\n=== Numerical Comparisons (Churned vs Retained) ===")
    print(num_results.to_string(index=False))
    print(f"\nGenerated {len(charts)} EDA charts in {CHARTS_DIR}")
