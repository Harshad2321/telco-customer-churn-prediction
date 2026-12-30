"""Unit tests for CV-based selection, provenance, artifacts, inspection, and DAG."""

from __future__ import annotations

import importlib.util
import tempfile
from pathlib import Path
from types import SimpleNamespace

import joblib
import numpy as np
import pandas as pd
import pytest

from metaflow_pipeline.data_utils import (
    DEFAULT_DATA_PATH,
    FEATURE_COLUMNS,
    HISTORICAL_TEST_SPLIT_DISCLOSURE,
    collect_environment_info,
    compute_file_sha256,
    evaluate_cross_validation,
    evaluate_predictions,
    get_git_commit_sha,
    ingest_data,
    preprocess_dataset,
    resolve_run_output_dir,
    select_best_model_by_cv,
    split_stratified,
    validate_raw_data,
)
from metaflow_pipeline.inspect_runs import (
    inspect_single_run,
    list_historical_runs,
    main as inspect_main,
)
from metaflow_pipeline.models_config import build_model_pipeline, list_model_names

HAS_METAFLOW = importlib.util.find_spec("metaflow") is not None


@pytest.fixture(scope="module")
def raw_telco_df() -> pd.DataFrame:
    return ingest_data()


def test_ingest_real_dataset(raw_telco_df: pd.DataFrame) -> None:
    assert raw_telco_df.shape == (7043, 21)
    assert "Churn" in raw_telco_df.columns
    assert "customerID" in raw_telco_df.columns


def test_dataset_sha256_is_deterministic() -> None:
    h1 = compute_file_sha256(DEFAULT_DATA_PATH)
    h2 = compute_file_sha256(DEFAULT_DATA_PATH)
    assert len(h1) == 64
    assert h1 == h2


def test_dataset_sha256_missing_file_raises() -> None:
    with pytest.raises(FileNotFoundError):
        compute_file_sha256("/nonexistent/file.csv")


def test_get_git_commit_sha_returns_hex_or_none() -> None:
    sha = get_git_commit_sha()
    assert sha is None or (len(sha) >= 7 and all(c in "0123456789abcdef" for c in sha.lower()))


def test_validate_raw_data_passes(raw_telco_df: pd.DataFrame) -> None:
    report = validate_raw_data(raw_telco_df)
    assert report["status"] == "passed"
    assert report["row_count"] == 7043
    assert report["column_count"] == 21
    assert report["missing_total_charges_after_coercion"] == 11
    assert report["duplicate_rows"] == 0
    assert report["duplicate_customer_ids"] == 0
    assert 0.26 < report["churn_positive_rate"] < 0.27


def test_validate_raw_data_rejects_empty() -> None:
    with pytest.raises(ValueError, match="empty"):
        validate_raw_data(pd.DataFrame())


def test_validate_raw_data_rejects_missing_columns(raw_telco_df: pd.DataFrame) -> None:
    broken = raw_telco_df.drop(columns=["Contract", "MonthlyCharges"])
    with pytest.raises(ValueError, match="Missing required columns"):
        validate_raw_data(broken)


def test_validate_raw_data_rejects_invalid_target(raw_telco_df: pd.DataFrame) -> None:
    broken = raw_telco_df.copy()
    broken.loc[broken.index[0], "Churn"] = "Maybe"
    with pytest.raises(ValueError, match="Unexpected values"):
        validate_raw_data(broken)


def test_validate_raw_data_rejects_missing_target(raw_telco_df: pd.DataFrame) -> None:
    broken = raw_telco_df.copy()
    broken.loc[broken.index[0], "Churn"] = np.nan
    with pytest.raises(ValueError, match="missing values"):
        validate_raw_data(broken)


def test_validate_raw_data_rejects_negative_tenure(raw_telco_df: pd.DataFrame) -> None:
    broken = raw_telco_df.copy()
    broken.loc[broken.index[0], "tenure"] = -3
    with pytest.raises(ValueError, match="negative values"):
        validate_raw_data(broken)


def test_validate_raw_data_rejects_negative_monthly_charges(raw_telco_df: pd.DataFrame) -> None:
    broken = raw_telco_df.copy()
    broken.loc[broken.index[0], "MonthlyCharges"] = -12.5
    with pytest.raises(ValueError, match="negative values"):
        validate_raw_data(broken)


def test_validate_raw_data_duplicate_customer_ids(raw_telco_df: pd.DataFrame) -> None:
    dup = raw_telco_df.copy()
    dup.loc[dup.index[1], "customerID"] = dup.loc[dup.index[0], "customerID"]

    with pytest.raises(ValueError, match="Duplicate values detected"):
        validate_raw_data(dup, allow_duplicate_ids=False)

    report = validate_raw_data(dup, allow_duplicate_ids=True)
    assert report["duplicate_customer_ids"] == 1
    assert report["allow_duplicate_ids"] is True


def test_preprocess_dataset_preserves_leakage_safety(raw_telco_df: pd.DataFrame) -> None:
    X, y, summary = preprocess_dataset(raw_telco_df)
    assert list(X.columns) == FEATURE_COLUMNS
    assert len(X) == 7043
    assert len(y) == 7043
    assert set(y.unique()) == {0, 1}
    # TotalCharges must remain NaN prior to splitting / CV folds
    assert int(X["TotalCharges"].isna().sum()) == 11
    assert summary["missing_before_imputation"]["TotalCharges"] == 11
    assert summary["feature_count"] == 19


def test_split_stratified_reproducible_and_discloses_history(raw_telco_df: pd.DataFrame) -> None:
    X, y, _ = preprocess_dataset(raw_telco_df)
    X_dev1, X_te1, y_dev1, y_te1, info1 = split_stratified(X, y, test_size=0.2, random_state=42)
    X_dev2, X_te2, y_dev2, y_te2, info2 = split_stratified(X, y, test_size=0.2, random_state=42)

    assert len(X_dev1) == 5634
    assert len(X_te1) == 1409
    assert abs(info1["dev_churn_rate"] - info1["test_churn_rate"]) < 0.002
    assert info1["evaluation_type"] == "retrospective"
    assert info1["test_split_is_fresh_untouched"] is False
    assert "already been examined" in info1["test_split_disclosure"]
    assert info1["test_split_disclosure"] == HISTORICAL_TEST_SPLIT_DISCLOSURE
    pd.testing.assert_index_equal(X_dev1.index, X_dev2.index)
    pd.testing.assert_index_equal(X_te1.index, X_te2.index)
    assert info1 == info2


def test_split_stratified_invalid_test_size(raw_telco_df: pd.DataFrame) -> None:
    X, y, _ = preprocess_dataset(raw_telco_df)
    with pytest.raises(ValueError, match="test_size"):
        split_stratified(X, y, test_size=1.2)


def test_evaluate_cross_validation_5fold_dev_only(raw_telco_df: pd.DataFrame) -> None:
    X, y, _ = preprocess_dataset(raw_telco_df)
    X_dev, _, y_dev, _, _ = split_stratified(X, y, test_size=0.2, random_state=42)

    nan_rows = X_dev[X_dev["TotalCharges"].isna()].index[:2]
    other_rows = X_dev.drop(index=nan_rows).index[:250]
    sub_idx = list(nan_rows) + list(other_rows)
    X_sub = X_dev.loc[sub_idx]
    y_sub = y_dev.loc[sub_idx]

    cv = evaluate_cross_validation(
        model_name="logistic_regression_balanced",
        pipeline_factory=lambda: build_model_pipeline("logistic_regression_balanced", 42),
        X_dev=X_sub,
        y_dev=y_sub,
        n_splits=5,
        random_state=42,
    )
    assert cv["n_splits"] == 5
    assert len(cv["folds"]) == 5
    assert sum(f["val_rows"] for f in cv["folds"]) == len(X_sub)
    assert 0.0 <= cv["mean_recall"] <= 1.0
    assert 0.0 <= cv["mean_f1_score"] <= 1.0
    assert 0.0 <= cv["mean_roc_auc"] <= 1.0
    assert cv["std_recall"] >= 0.0


def test_evaluate_cross_validation_rejects_invalid_splits(raw_telco_df: pd.DataFrame) -> None:
    X, y, _ = preprocess_dataset(raw_telco_df)
    with pytest.raises(ValueError, match="n_splits"):
        evaluate_cross_validation(
            model_name="logistic_regression_baseline",
            pipeline_factory=lambda: build_model_pipeline("logistic_regression_baseline", 42),
            X_dev=X.iloc[:50],
            y_dev=y.iloc[:50],
            n_splits=1,
        )


def test_model_registry_and_pipeline_handles_nan(raw_telco_df: pd.DataFrame) -> None:
    model_names = list_model_names()
    assert len(model_names) == 4
    assert "random_forest_balanced" in model_names
    assert "logistic_regression_balanced" in model_names

    X, y, _ = preprocess_dataset(raw_telco_df)
    nan_rows = X[X["TotalCharges"].isna()].index
    sample_idx = list(nan_rows[:2]) + list(X.index[:200])
    X_sub = X.loc[sample_idx]
    y_sub = y.loc[sample_idx]

    pipe = build_model_pipeline("logistic_regression_balanced", random_state=42)
    pipe.fit(X_sub, y_sub)
    probs = pipe.predict_proba(X_sub)[:, 1]
    assert probs.shape == (len(X_sub),)
    assert np.all((probs >= 0.0) & (probs <= 1.0))

    with tempfile.TemporaryDirectory() as tmpdir:
        artifact = Path(tmpdir) / "model.joblib"
        joblib.dump(pipe, artifact)
        loaded = joblib.load(artifact)
        loaded_probs = loaded.predict_proba(X_sub)[:, 1]
        np.testing.assert_allclose(probs, loaded_probs)


def test_build_model_pipeline_rejects_unknown_model() -> None:
    with pytest.raises(ValueError, match="Unknown model_name"):
        build_model_pipeline("non_existent_model")


def test_evaluate_predictions_metrics_consistency() -> None:
    y_true = np.array([0, 0, 1, 1, 1, 0])
    y_pred = np.array([0, 1, 1, 1, 0, 0])
    y_proba = np.array([0.1, 0.6, 0.8, 0.9, 0.4, 0.2])

    m = evaluate_predictions("dummy", y_true, y_pred, y_proba)
    assert m["model_name"] == "dummy"
    assert m["recall"] == round(2 / 3, 4)
    assert m["precision"] == round(2 / 3, 4)
    assert m["accuracy"] == round(4 / 6, 4)
    assert m["confusion_matrix"] == {"tn": 2, "fp": 1, "fn": 1, "tp": 2}
    assert sum(m["confusion_matrix"].values()) == len(y_true)


def test_select_best_model_by_cv_ignores_test_metrics_and_breaks_ties() -> None:
    results = [
        {
            "model_name": "high_test_recall_low_cv_recall",
            "cv_metrics": {"mean_recall": 0.52, "mean_f1_score": 0.65, "mean_roc_auc": 0.86},
            "test_metrics": {"recall": 0.99, "f1_score": 0.99, "roc_auc": 0.99},
        },
        {
            "model_name": "recall_tie_lower_f1",
            "cv_metrics": {"mean_recall": 0.79, "mean_f1_score": 0.60, "mean_roc_auc": 0.85},
            "test_metrics": {"recall": 0.95},
        },
        {
            "model_name": "recall_tie_higher_f1_lower_auc",
            "cv_metrics": {"mean_recall": 0.79, "mean_f1_score": 0.62, "mean_roc_auc": 0.83},
        },
        {
            "model_name": "recall_tie_higher_f1_higher_auc",
            "cv_metrics": {"mean_recall": 0.79, "mean_f1_score": 0.62, "mean_roc_auc": 0.84},
            "test_metrics": {"recall": 0.40},
        },
    ]
    winner = select_best_model_by_cv(results)
    assert winner["model_name"] == "recall_tie_higher_f1_higher_auc"


def test_select_best_model_by_cv_rejects_empty() -> None:
    with pytest.raises(ValueError, match="empty"):
        select_best_model_by_cv([])


def test_resolve_run_output_dir_isolates_runs() -> None:
    base = Path("/tmp/artifacts")
    d1 = resolve_run_output_dir(base, "run-101")
    d2 = resolve_run_output_dir(base, "run-102")
    assert d1 != d2
    assert d1.name == "run-101"
    assert d2.name == "run-102"
    with pytest.raises(ValueError, match="run_id"):
        resolve_run_output_dir(base, "   ")


def test_collect_environment_info_records_exact_versions() -> None:
    info = collect_environment_info()
    assert "python_version" in info
    assert "platform" in info
    assert "key_packages" in info
    assert "installed_packages" in info
    assert info["key_packages"]["scikit-learn"] != "not-installed"
    assert info["key_packages"]["pandas"] != "not-installed"
    assert info["key_packages"]["numpy"] != "not-installed"


def test_inspect_runs_handles_missing_flow_and_unknown_run() -> None:
    def missing_flow(_name):
        raise KeyError("not found")

    assert list_historical_runs(
        flow_name="MissingFlow",
        flow_cls=missing_flow,
        namespace_fn=lambda _: None,
    ) == []

    with pytest.raises(LookupError, match="was not found"):
        inspect_single_run(
            flow_name="MissingFlow",
            run_id="999",
            flow_cls=missing_flow,
            namespace_fn=lambda _: None,
        )


def test_inspect_runs_handles_incomplete_and_missing_artifacts() -> None:
    incomplete_run = SimpleNamespace(
        id="1001",
        pathspec="ChurnIQTrainFlow/1001",
        successful=False,
        finished=False,
        created_at="2026-12-30 10:00:00",
        finished_at=None,
        steps=lambda: [],
    )
    ok_missing_data_run = SimpleNamespace(
        id="1002",
        pathspec="ChurnIQTrainFlow/1002",
        successful=True,
        finished=True,
        created_at="2026-12-30 10:05:00",
        finished_at="2026-12-30 10:06:00",
        data=SimpleNamespace(),
        steps=lambda: [],
    )

    class StubFlow:
        def __init__(self, _name):
            self._runs = {"1001": incomplete_run, "1002": ok_missing_data_run}
            self.latest_successful_run = ok_missing_data_run

        def runs(self):
            return list(self._runs.values())

        def __getitem__(self, key):
            return self._runs[key]

    rows = list_historical_runs(flow_cls=StubFlow, namespace_fn=lambda _: None)
    assert [r["status"] for r in rows] == ["INCOMPLETE", "SUCCESS"]
    assert rows[1]["best_model_name"] is None

    detail = inspect_single_run(run_id="1001", flow_cls=StubFlow, namespace_fn=lambda _: None)
    assert detail["status"] == "INCOMPLETE"
    assert detail["best_model_name"] is None

    with pytest.raises(LookupError, match="Run ID 'does-not-exist'"):
        inspect_single_run(
            run_id="does-not-exist",
            flow_cls=StubFlow,
            namespace_fn=lambda _: None,
        )


def test_inspect_main_rejects_invalid_limit() -> None:
    assert inspect_main(["--limit", "0"]) == 2


@pytest.mark.skipif(not HAS_METAFLOW, reason="Metaflow not installed in this environment")
def test_metaflow_flow_imports_and_declares_v2_steps() -> None:
    from metaflow_pipeline.churn_flow import ChurnIQTrainFlow

    expected_steps = {
        "start",
        "preprocess",
        "train_model",
        "join_models",
        "refit_and_evaluate",
        "persist_artifacts",
        "end",
    }
    declared = {name for name in dir(ChurnIQTrainFlow) if callable(getattr(ChurnIQTrainFlow, name))}
    assert expected_steps.issubset(declared)
