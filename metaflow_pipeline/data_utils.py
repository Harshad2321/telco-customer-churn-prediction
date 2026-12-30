"""Data ingestion, validation, provenance, CV, splitting, and metric utilities.

Reuses ChurnIQ's existing ``src.data_cleaning`` module so raw data loading
and cleaning remain consistent with the main repository without modifying it.
"""

from __future__ import annotations

import hashlib
import importlib.metadata
import os
import platform
import subprocess
import sys
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    log_loss,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

PIPELINE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = PIPELINE_DIR.parent

# Ensure the repository root is importable so we can reuse src.data_cleaning
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.data_cleaning import (  # noqa: E402
    DEFAULT_DATA_PATH,
    clean_telco_data,
    get_dataset_overview,
    load_raw_data,
)

# Exact 19 ML features used by models/telco_churn_pipeline.joblib and backend/
NUMERIC_FEATURES: List[str] = [
    "SeniorCitizen",
    "tenure",
    "MonthlyCharges",
    "TotalCharges",
]

CATEGORICAL_FEATURES: List[str] = [
    "gender",
    "Partner",
    "Dependents",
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
]

FEATURE_COLUMNS: List[str] = NUMERIC_FEATURES + CATEGORICAL_FEATURES
TARGET_COLUMN: str = "Churn"
ID_COLUMN: str = "customerID"
REQUIRED_RAW_COLUMNS: List[str] = [ID_COLUMN] + FEATURE_COLUMNS + [TARGET_COLUMN]
VALID_CHURN_VALUES = {"Yes", "No"}

HISTORICAL_TEST_SPLIT_DISCLOSURE: str = (
    "IMPORTANT: This designated 20% test split (1,409 rows, random_state=42) matches the "
    "repository's historical notebook/backend evaluation split and has already been examined "
    "in prior ChurnIQ experiments (including earlier Metaflow run 1798637361087581). "
    "It must NOT be described as a fresh, untouched blind test set. "
    "Model selection in this pipeline uses stratified 5-fold cross-validation strictly on the "
    "80% development split (5,634 rows), so final test-split metrics must be reported as a "
    "retrospective evaluation until genuinely new customer data is available."
)

TRACKED_PACKAGES: List[str] = [
    "metaflow",
    "scikit-learn",
    "pandas",
    "numpy",
    "scipy",
    "joblib",
    "pytest",
]


def compute_file_sha256(filepath: Path | str) -> str:
    """Compute SHA-256 hex digest of a file for dataset provenance."""
    path = Path(filepath)
    if not path.exists():
        raise FileNotFoundError(f"File not found for hashing: {path}")
    hasher = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def get_git_commit_sha(cwd: Optional[Path] = None) -> Optional[str]:
    """Return the current Git commit SHA from env or local repo, if available."""
    env_sha = os.getenv("GIT_COMMIT_SHA", "").strip()
    if env_sha:
        return env_sha
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=str(cwd or PROJECT_ROOT),
            capture_output=True,
            text=True,
            check=True,
            timeout=5,
        )
        sha = result.stdout.strip()
        return sha or None
    except (OSError, subprocess.SubprocessError):
        return None


def ingest_data(data_path: Path | str | None = None) -> pd.DataFrame:
    """Load the raw IBM Telco Customer Churn dataset using src.data_cleaning."""
    resolved = Path(data_path) if data_path is not None else DEFAULT_DATA_PATH
    return load_raw_data(resolved)


def validate_raw_data(
    df: pd.DataFrame,
    allow_duplicate_ids: bool = False,
) -> Dict[str, Any]:
    """Validate schema, target values, duplicates, emptiness, and value bounds.

    Raises ValueError on critical contract violations so the Metaflow DAG
    fails fast before training begins.
    """
    if not isinstance(df, pd.DataFrame) or df.empty:
        raise ValueError("Dataset is empty or not a valid pandas DataFrame.")

    missing_columns = [col for col in REQUIRED_RAW_COLUMNS if col not in df.columns]
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")

    raw_churn_values = set(df[TARGET_COLUMN].dropna().astype(str).str.strip().unique())
    if not raw_churn_values:
        raise ValueError(f"Target column '{TARGET_COLUMN}' contains no non-null values.")
    unexpected_targets = raw_churn_values - VALID_CHURN_VALUES
    if unexpected_targets:
        raise ValueError(
            f"Unexpected values in '{TARGET_COLUMN}': {sorted(unexpected_targets)}. "
            f"Expected subset of {sorted(VALID_CHURN_VALUES)}."
        )
    if df[TARGET_COLUMN].isna().any():
        raise ValueError(f"Target column '{TARGET_COLUMN}' contains missing values.")

    if df[ID_COLUMN].isna().any():
        raise ValueError(f"Identifier column '{ID_COLUMN}' contains missing values.")

    duplicate_rows = int(df.duplicated().sum())
    duplicate_ids = int(df[ID_COLUMN].duplicated().sum())
    if duplicate_ids > 0 and not allow_duplicate_ids:
        raise ValueError(
            f"Duplicate values detected in '{ID_COLUMN}': {duplicate_ids} duplicate ID(s)."
        )

    total_charges_coerced = pd.to_numeric(
        df["TotalCharges"].astype(str).str.strip(), errors="coerce"
    )
    blank_total_charges = int(total_charges_coerced.isna().sum())

    if (pd.to_numeric(df["tenure"], errors="coerce") < 0).any():
        raise ValueError("Column 'tenure' contains negative values.")
    if (pd.to_numeric(df["MonthlyCharges"], errors="coerce") < 0).any():
        raise ValueError("Column 'MonthlyCharges' contains negative values.")

    churn_rate = float(
        (df[TARGET_COLUMN].astype(str).str.strip() == "Yes").mean()
    )

    return {
        "row_count": int(len(df)),
        "column_count": int(df.shape[1]),
        "duplicate_rows": duplicate_rows,
        "duplicate_customer_ids": duplicate_ids,
        "allow_duplicate_ids": bool(allow_duplicate_ids),
        "missing_total_charges_after_coercion": blank_total_charges,
        "churn_positive_rate": round(churn_rate, 6),
        "required_columns_verified": len(REQUIRED_RAW_COLUMNS),
        "status": "passed",
    }


def preprocess_dataset(df_raw: pd.DataFrame) -> Tuple[pd.DataFrame, pd.Series, Dict[str, Any]]:
    """Clean raw Telco data for ML without leaking target or imputing TotalCharges.

    Reuses ``src.data_cleaning.clean_telco_data(impute_total_charges=False)`` so
    missing ``TotalCharges`` values are imputed strictly inside the sklearn
    ``Pipeline`` after splitting / inside each CV fold.
    """
    cleaned = clean_telco_data(df_raw, impute_total_charges=False)
    overview = get_dataset_overview(cleaned)

    X = cleaned[FEATURE_COLUMNS].copy()
    y = cleaned["ChurnFlag"].astype(int).copy()

    for col in NUMERIC_FEATURES:
        X[col] = pd.to_numeric(X[col], errors="coerce")

    summary = {
        "rows": overview["rows"],
        "feature_count": len(FEATURE_COLUMNS),
        "numeric_features": NUMERIC_FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        "target_counts": {str(k): int(v) for k, v in overview["target_counts"].items()},
        "target_pct": {str(k): float(v) for k, v in overview["target_pct"].items()},
        "missing_before_imputation": {
            str(k): int(v) for k, v in X.isna().sum().to_dict().items() if v > 0
        },
    }
    return X, y, summary


def split_stratified(
    X: pd.DataFrame,
    y: pd.Series,
    test_size: float = 0.2,
    random_state: int = 42,
) -> Tuple[pd.DataFrame, pd.DataFrame, pd.Series, pd.Series, Dict[str, Any]]:
    """Perform a reproducible stratified development/test split."""
    if not 0.0 < test_size < 1.0:
        raise ValueError(f"test_size must be between 0 and 1, got {test_size}.")

    X_dev, X_test, y_dev, y_test = train_test_split(
        X,
        y,
        test_size=test_size,
        stratify=y,
        random_state=random_state,
    )

    split_info = {
        "test_size": float(test_size),
        "random_state": int(random_state),
        "dev_rows": int(len(X_dev)),
        "test_rows": int(len(X_test)),
        "dev_churn_rate": round(float(y_dev.mean()), 6),
        "test_churn_rate": round(float(y_test.mean()), 6),
        "evaluation_type": "retrospective",
        "test_split_is_fresh_untouched": False,
        "test_split_disclosure": HISTORICAL_TEST_SPLIT_DISCLOSURE,
    }
    return X_dev, X_test, y_dev, y_test, split_info


def build_preprocessor() -> ColumnTransformer:
    """Build ChurnIQ's leakage-safe ColumnTransformer matching the existing model."""
    numeric_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("num", numeric_transformer, NUMERIC_FEATURES),
            ("cat", categorical_transformer, CATEGORICAL_FEATURES),
        ]
    )


def evaluate_predictions(
    model_name: str,
    y_true: np.ndarray | pd.Series,
    y_pred: np.ndarray,
    y_proba: np.ndarray,
) -> Dict[str, Any]:
    """Compute comprehensive binary classification metrics focused on churn (1)."""
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {
        "model_name": model_name,
        "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
        "precision": round(float(precision_score(y_true, y_pred, pos_label=1, zero_division=0)), 4),
        "recall": round(float(recall_score(y_true, y_pred, pos_label=1, zero_division=0)), 4),
        "f1_score": round(float(f1_score(y_true, y_pred, pos_label=1, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(y_true, y_proba)), 4),
        "log_loss": round(float(log_loss(y_true, y_proba)), 4),
        "confusion_matrix": {
            "tn": int(tn),
            "fp": int(fp),
            "fn": int(fn),
            "tp": int(tp),
        },
    }


def evaluate_cross_validation(
    model_name: str,
    pipeline_factory: Callable[[], Pipeline],
    X_dev: pd.DataFrame,
    y_dev: pd.Series,
    n_splits: int = 5,
    random_state: int = 42,
) -> Dict[str, Any]:
    """Run stratified k-fold cross-validation strictly on the development split.

    A fresh ``Pipeline`` is instantiated inside every fold so imputation,
    scaling, and one-hot encoding are fit strictly on each fold's training rows.
    """
    if n_splits < 2:
        raise ValueError(f"n_splits must be at least 2, got {n_splits}.")

    skf = StratifiedKFold(n_splits=n_splits, shuffle=True, random_state=random_state)
    fold_metrics: List[Dict[str, Any]] = []

    for fold_idx, (train_idx, val_idx) in enumerate(skf.split(X_dev, y_dev), start=1):
        X_fold_train = X_dev.iloc[train_idx]
        y_fold_train = y_dev.iloc[train_idx]
        X_fold_val = X_dev.iloc[val_idx]
        y_fold_val = y_dev.iloc[val_idx]

        fold_pipe = pipeline_factory()
        fold_pipe.fit(X_fold_train, y_fold_train)

        y_pred = fold_pipe.predict(X_fold_val)
        y_proba = fold_pipe.predict_proba(X_fold_val)[:, 1]
        metrics = evaluate_predictions(model_name, y_fold_val, y_pred, y_proba)
        metrics["fold"] = fold_idx
        metrics["train_rows"] = int(len(X_fold_train))
        metrics["val_rows"] = int(len(X_fold_val))
        fold_metrics.append(metrics)

    metric_keys = ["accuracy", "precision", "recall", "f1_score", "roc_auc", "log_loss"]
    summary: Dict[str, Any] = {
        "model_name": model_name,
        "n_splits": int(n_splits),
        "random_state": int(random_state),
        "folds": fold_metrics,
    }
    for key in metric_keys:
        vals = np.array([fm[key] for fm in fold_metrics], dtype=float)
        summary[f"mean_{key}"] = round(float(np.mean(vals)), 4)
        summary[f"std_{key}"] = round(float(np.std(vals, ddof=1)), 4)

    return summary


def select_best_model_by_cv(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Select the best model by mean CV recall, breaking ties by mean F1 then ROC-AUC.

    Intentionally reads only ``r["cv_metrics"]`` so any test-set metrics are ignored.
    """
    if not results:
        raise ValueError("Cannot select a best model from an empty results list.")

    ranked = sorted(
        results,
        key=lambda r: (
            r["cv_metrics"]["mean_recall"],
            r["cv_metrics"]["mean_f1_score"],
            r["cv_metrics"]["mean_roc_auc"],
        ),
        reverse=True,
    )
    return ranked[0]


def collect_environment_info() -> Dict[str, Any]:
    """Capture exact runtime and dependency versions for reproducibility."""
    key_versions: Dict[str, str] = {}
    for pkg in TRACKED_PACKAGES:
        try:
            key_versions[pkg] = importlib.metadata.version(pkg)
        except importlib.metadata.PackageNotFoundError:
            key_versions[pkg] = "not-installed"

    all_packages: Dict[str, str] = {}
    for dist in importlib.metadata.distributions():
        name = dist.metadata.get("Name")
        if name:
            all_packages[name.lower()] = dist.version

    return {
        "python_version": platform.python_version(),
        "python_implementation": platform.python_implementation(),
        "platform": platform.platform(),
        "key_packages": key_versions,
        "installed_packages": dict(sorted(all_packages.items())),
    }


def resolve_run_output_dir(base_output_dir: Path | str, run_id: str) -> Path:
    """Return a run-ID-scoped directory so prior experiment artifacts are never overwritten."""
    safe_run_id = str(run_id).strip()
    if not safe_run_id:
        raise ValueError("run_id must be a non-empty string.")
    return Path(base_output_dir) / safe_run_id
