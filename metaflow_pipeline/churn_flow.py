"""Metaflow DAG for ChurnIQ using 5-fold CV selection and single-model refit.

DAG topology:
    start (ingest, validate, dataset hash, git commit, env & disclosure)
      -> preprocess (clean & stratified dev/test split)
      -> train_model [foreach model_names, @retry] (5-fold CV on dev split ONLY)
      -> join_models (compare CV metrics, select best by mean CV recall)
      -> refit_and_evaluate (refit ONLY selected model on full dev; retrospective test eval)
      -> persist_artifacts (export to artifacts/<run_id>/ + Metaflow datastore)
      -> end (final summary & historical test-split disclosure)

Controlled failure/recovery hooks (for reproducibility & resilience demos):
    CHURNIQ_SIMULATE_TRANSIENT_FAILURE=<model_name>
        Raises a RuntimeError on attempt 0 inside that foreach branch;
        Metaflow's @retry(times=1) automatically retries and succeeds.
    CHURNIQ_SIMULATE_REFIT_FAILURE=1
        Raises a RuntimeError in refit_and_evaluate so the run halts after
        join_models completes; run `churn_flow.py resume --origin-run-id <ID>`
        with the variable unset to resume without recomputing CV branches.
"""

from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import joblib
import pandas as pd
from metaflow import FlowSpec, Parameter, current, retry, step

# Ensure repository root is importable when executed as a standalone script
_THIS_DIR = Path(__file__).resolve().parent
_PROJECT_ROOT = _THIS_DIR.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from metaflow_pipeline.data_utils import (  # noqa: E402
    DEFAULT_DATA_PATH,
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
from metaflow_pipeline.models_config import (  # noqa: E402
    build_model_pipeline,
    list_model_names,
)


class ChurnIQTrainFlow(FlowSpec):
    """Leakage-safe Metaflow CV selection and artifact pipeline for ChurnIQ."""

    data_path = Parameter(
        "data_path",
        help="Path to the raw IBM Telco Customer Churn CSV file.",
        default=str(DEFAULT_DATA_PATH),
    )

    test_size = Parameter(
        "test_size",
        help="Fraction reserved for the designated historical evaluation split.",
        default=0.2,
        type=float,
    )

    cv_splits = Parameter(
        "cv_splits",
        help="Number of stratified cross-validation folds on development data.",
        default=5,
        type=int,
    )

    random_state = Parameter(
        "random_state",
        help="Random seed for reproducible splitting, CV folds, and models.",
        default=42,
        type=int,
    )

    output_dir = Parameter(
        "output_dir",
        help="Base directory; each run exports into <output_dir>/<run_id>/.",
        default=str(_THIS_DIR / "artifacts"),
    )

    @step
    def start(self):
        """Step 1: Ingest dataset, validate schema, record provenance & versions."""
        self.run_started_at = datetime.now(timezone.utc).isoformat()
        resolved_path = Path(self.data_path).resolve()
        self.data_path_resolved = str(resolved_path)
        self.dataset_sha256 = compute_file_sha256(resolved_path)
        self.git_commit = get_git_commit_sha()
        self.test_split_disclosure = HISTORICAL_TEST_SPLIT_DISCLOSURE
        self.environment_info = collect_environment_info()

        print(f"[{current.flow_name}/{current.run_id}] Loading dataset from: {self.data_path_resolved}")
        raw_df = ingest_data(self.data_path_resolved)
        self.raw_validation = validate_raw_data(raw_df)
        self.raw_df = raw_df

        print(
            "Validation passed: "
            f"{self.raw_validation['row_count']} rows, "
            f"{self.raw_validation['column_count']} columns, "
            f"{self.raw_validation['duplicate_customer_ids']} duplicate IDs, "
            f"{self.raw_validation['missing_total_charges_after_coercion']} blank TotalCharges rows, "
            f"churn rate = {self.raw_validation['churn_positive_rate']:.4f}"
        )
        print(f"Dataset SHA-256: {self.dataset_sha256}")
        print(f"Git commit     : {self.git_commit or 'unavailable'}")
        print(
            f"Environment    : Python {self.environment_info['python_version']}, "
            f"key packages = {self.environment_info['key_packages']}"
        )
        print(f"DISCLOSURE     : {self.test_split_disclosure}")
        self.next(self.preprocess)

    @step
    def preprocess(self):
        """Step 2 & 3: Reproducible preprocessing and stratified dev/test split."""
        X, y, summary = preprocess_dataset(self.raw_df)
        X_dev, X_test, y_dev, y_test, split_info = split_stratified(
            X,
            y,
            test_size=self.test_size,
            random_state=self.random_state,
        )

        self.preprocessing_summary = summary
        self.split_info = split_info
        self.X_dev = X_dev
        self.y_dev = y_dev
        self.X_test = X_test
        self.y_test = y_test
        self.model_names = list_model_names()

        del self.raw_df

        print(
            f"Stratified split complete: "
            f"{split_info['dev_rows']} dev (churn={split_info['dev_churn_rate']:.4f}) / "
            f"{split_info['test_rows']} designated test (churn={split_info['test_churn_rate']:.4f})"
        )
        print(
            f"Launching parallel foreach {self.cv_splits}-fold CV on DEV data ONLY "
            f"for models: {self.model_names}"
        )
        self.next(self.train_model, foreach="model_names")

    @retry(times=1, minutes_between_retries=0)
    @step
    def train_model(self):
        """Step 4: Run stratified k-fold CV for one model on development data ONLY."""
        model_name: str = self.input
        retry_count = int(getattr(current, "retry_count", 0))
        fail_target = os.getenv("CHURNIQ_SIMULATE_TRANSIENT_FAILURE", "").strip()

        if fail_target and fail_target == model_name and retry_count == 0:
            raise RuntimeError(
                f"Simulated transient failure in train_model for '{model_name}' "
                f"(attempt={retry_count}). Expecting Metaflow @retry recovery."
            )

        t0 = time.perf_counter()
        cv_metrics = evaluate_cross_validation(
            model_name=model_name,
            pipeline_factory=lambda: build_model_pipeline(
                model_name, random_state=self.random_state
            ),
            X_dev=self.X_dev,
            y_dev=self.y_dev,
            n_splits=self.cv_splits,
            random_state=self.random_state,
        )
        cv_seconds = round(time.perf_counter() - t0, 3)
        cv_metrics["cv_seconds"] = cv_seconds
        cv_metrics["retry_count"] = retry_count
        cv_metrics["model_params"] = build_model_pipeline(
            model_name, random_state=self.random_state
        ).named_steps["classifier"].get_params()

        self.model_name = model_name
        self.cv_metrics = cv_metrics
        self.retry_count = retry_count

        print(
            f"CV complete for {model_name} (attempt={retry_count}) in {cv_seconds:.2f}s | "
            f"Mean Recall={cv_metrics['mean_recall']:.4f} (±{cv_metrics['std_recall']:.4f}), "
            f"Mean F1={cv_metrics['mean_f1_score']:.4f} (±{cv_metrics['std_f1_score']:.4f}), "
            f"Mean ROC-AUC={cv_metrics['mean_roc_auc']:.4f} (±{cv_metrics['std_roc_auc']:.4f})"
        )
        self.next(self.join_models)

    @step
    def join_models(self, inputs):
        """Step 5: Compare all models by CV metrics and select winner (no test set used)."""
        self.merge_artifacts(
            inputs,
            include=[
                "run_started_at",
                "data_path_resolved",
                "dataset_sha256",
                "git_commit",
                "test_split_disclosure",
                "environment_info",
                "raw_validation",
                "preprocessing_summary",
                "split_info",
                "model_names",
                "X_dev",
                "y_dev",
                "X_test",
                "y_test",
            ],
        )

        branch_results: List[Dict[str, Any]] = []
        cv_comparison_records: List[Dict[str, Any]] = []
        cv_fold_records: List[Dict[str, Any]] = []
        model_configs: Dict[str, Dict[str, Any]] = {}
        retry_summary: Dict[str, int] = {}

        for branch in inputs:
            cv_m = branch.cv_metrics
            branch_results.append({"model_name": branch.model_name, "cv_metrics": cv_m})
            retry_summary[branch.model_name] = int(branch.retry_count)
            model_configs[branch.model_name] = cv_m.get("model_params", {})
            cv_comparison_records.append(
                {
                    "model_name": branch.model_name,
                    "n_splits": cv_m["n_splits"],
                    "mean_recall": cv_m["mean_recall"],
                    "std_recall": cv_m["std_recall"],
                    "mean_f1_score": cv_m["mean_f1_score"],
                    "std_f1_score": cv_m["std_f1_score"],
                    "mean_roc_auc": cv_m["mean_roc_auc"],
                    "std_roc_auc": cv_m["std_roc_auc"],
                    "mean_precision": cv_m["mean_precision"],
                    "mean_accuracy": cv_m["mean_accuracy"],
                    "mean_log_loss": cv_m["mean_log_loss"],
                    "cv_seconds": cv_m["cv_seconds"],
                    "retry_count": cv_m["retry_count"],
                }
            )
            for fold_row in cv_m["folds"]:
                cv_fold_records.append(
                    {
                        "model_name": branch.model_name,
                        "fold": fold_row["fold"],
                        "train_rows": fold_row["train_rows"],
                        "val_rows": fold_row["val_rows"],
                        "recall": fold_row["recall"],
                        "f1_score": fold_row["f1_score"],
                        "roc_auc": fold_row["roc_auc"],
                        "precision": fold_row["precision"],
                        "accuracy": fold_row["accuracy"],
                        "log_loss": fold_row["log_loss"],
                    }
                )

        best_entry = select_best_model_by_cv(branch_results)
        self.best_model_name = best_entry["model_name"]
        self.best_cv_metrics = best_entry["cv_metrics"]
        self.model_configs = model_configs
        self.retry_summary = retry_summary
        self.cv_comparison_records = sorted(
            cv_comparison_records,
            key=lambda r: (r["mean_recall"], r["mean_f1_score"], r["mean_roc_auc"]),
            reverse=True,
        )
        self.cv_fold_records = cv_fold_records
        self.selection_criterion = (
            f"Highest mean {self.cv_splits}-fold stratified CV churn-class recall "
            "(pos_label=1) on development data; ties broken by mean CV F1-score then mean CV ROC-AUC."
        )

        print(f"\n=== {self.cv_splits}-Fold Stratified CV Comparison (Development Split Only) ===")
        for row in self.cv_comparison_records:
            marker = " <-- SELECTED" if row["model_name"] == self.best_model_name else ""
            print(
                f"  {row['model_name']:<30} "
                f"Recall={row['mean_recall']:.4f} (±{row['std_recall']:.4f}) | "
                f"F1={row['mean_f1_score']:.4f} | "
                f"AUC={row['mean_roc_auc']:.4f} | "
                f"Prec={row['mean_precision']:.4f} | "
                f"LogLoss={row['mean_log_loss']:.4f}{marker}"
            )
        self.next(self.refit_and_evaluate)

    @step
    def refit_and_evaluate(self):
        """Step 6: Refit ONLY the selected model on full dev data; evaluate retrospectively."""
        if os.getenv("CHURNIQ_SIMULATE_REFIT_FAILURE", "").strip() == "1":
            raise RuntimeError(
                "Simulated hard failure in refit_and_evaluate "
                "(CHURNIQ_SIMULATE_REFIT_FAILURE=1). "
                "Unset the env var and run `churn_flow.py resume --origin-run-id <RUN_ID>` "
                "to recover without re-running upstream CV steps."
            )

        t0 = time.perf_counter()
        best_pipeline = build_model_pipeline(
            self.best_model_name,
            random_state=self.random_state,
        )
        best_pipeline.fit(self.X_dev, self.y_dev)
        refit_seconds = round(time.perf_counter() - t0, 3)

        y_pred = best_pipeline.predict(self.X_test)
        y_proba = best_pipeline.predict_proba(self.X_test)[:, 1]
        test_metrics = evaluate_predictions(self.best_model_name, self.y_test, y_pred, y_proba)
        test_metrics["refit_seconds"] = refit_seconds
        test_metrics["dev_rows_used_for_refit"] = int(len(self.X_dev))
        test_metrics["test_rows_evaluated"] = int(len(self.X_test))
        test_metrics["evaluation_type"] = "retrospective"

        self.best_pipeline = best_pipeline
        self.best_model_params = best_pipeline.named_steps["classifier"].get_params()
        self.best_test_metrics = test_metrics
        self.best_metrics = test_metrics

        del self.X_dev, self.y_dev, self.X_test, self.y_test

        print("\n=== Single-Model Refit & Retrospective Designated Test-Split Evaluation ===")
        print(f"Selected Model     : {self.best_model_name} (refit in {refit_seconds:.2f}s)")
        print(
            f"Retrospective Test : Recall={test_metrics['recall']:.4f}, "
            f"F1={test_metrics['f1_score']:.4f}, "
            f"Precision={test_metrics['precision']:.4f}, "
            f"ROC-AUC={test_metrics['roc_auc']:.4f}, "
            f"Accuracy={test_metrics['accuracy']:.4f}, "
            f"LogLoss={test_metrics['log_loss']:.4f}"
        )
        print(f"Confusion Matrix   : {test_metrics['confusion_matrix']}")
        print(f"DISCLOSURE         : {self.test_split_disclosure}")
        self.next(self.persist_artifacts)

    @step
    def persist_artifacts(self):
        """Step 7: Export artifacts into a run-ID-specific directory to prevent overwrites."""
        run_out_dir = resolve_run_output_dir(self.output_dir, current.run_id)
        run_out_dir.mkdir(parents=True, exist_ok=True)

        model_file = run_out_dir / "best_model_pipeline.joblib"
        cv_results_file = run_out_dir / "cv_results.json"
        cv_folds_file = run_out_dir / "cv_folds.csv"
        cv_comparison_file = run_out_dir / "model_comparison_cv.csv"
        metrics_file = run_out_dir / "run_metrics.json"
        cm_file = run_out_dir / "confusion_matrix.json"
        environment_file = run_out_dir / "environment.json"
        metadata_file = run_out_dir / "run_metadata.json"

        joblib.dump(self.best_pipeline, model_file)
        pd.DataFrame(self.cv_comparison_records).to_csv(cv_comparison_file, index=False)
        pd.DataFrame(self.cv_fold_records).to_csv(cv_folds_file, index=False)
        environment_file.write_text(json.dumps(self.environment_info, indent=2), encoding="utf-8")

        cv_results_payload = {
            "flow_name": current.flow_name,
            "run_id": current.run_id,
            "cv_splits": self.cv_splits,
            "random_state": self.random_state,
            "selection_criterion": self.selection_criterion,
            "best_model_name": self.best_model_name,
            "summary": self.cv_comparison_records,
            "folds": self.cv_fold_records,
        }
        cv_results_file.write_text(json.dumps(cv_results_payload, indent=2), encoding="utf-8")

        cm = self.best_test_metrics["confusion_matrix"]
        total_eval = cm["tn"] + cm["fp"] + cm["fn"] + cm["tp"]
        cm_payload = {
            "flow_name": current.flow_name,
            "run_id": current.run_id,
            "model_name": self.best_model_name,
            "evaluation_type": "retrospective",
            "labels": ["No Churn (0)", "Churn (1)"],
            "matrix": [[cm["tn"], cm["fp"]], [cm["fn"], cm["tp"]]],
            "counts": cm,
            "total_samples": total_eval,
        }
        cm_file.write_text(json.dumps(cm_payload, indent=2), encoding="utf-8")

        run_metrics_payload = {
            "flow_name": current.flow_name,
            "run_id": current.run_id,
            "evaluation_type": "retrospective",
            "selection_criterion": self.selection_criterion,
            "test_split_is_fresh_untouched": False,
            "test_split_disclosure": self.test_split_disclosure,
            "best_model_name": self.best_model_name,
            "best_model_params": self.best_model_params,
            "best_cv_metrics": self.best_cv_metrics,
            "best_test_metrics": self.best_test_metrics,
            "all_models_cv": self.cv_comparison_records,
            "retry_summary": self.retry_summary,
        }
        metrics_file.write_text(json.dumps(run_metrics_payload, indent=2), encoding="utf-8")

        run_metadata_payload = {
            "flow_name": current.flow_name,
            "run_id": current.run_id,
            "run_started_at": self.run_started_at,
            "run_completed_at": datetime.now(timezone.utc).isoformat(),
            "git_commit": self.git_commit,
            "dataset": {
                "path": self.data_path_resolved,
                "sha256": self.dataset_sha256,
                "rows": self.raw_validation["row_count"],
                "columns": self.raw_validation["column_count"],
            },
            "evaluation_type": "retrospective",
            "test_split_is_fresh_untouched": False,
            "test_split_disclosure": self.test_split_disclosure,
            "raw_validation": self.raw_validation,
            "preprocessing_summary": self.preprocessing_summary,
            "split_info": self.split_info,
            "parameters": {
                "test_size": self.test_size,
                "cv_splits": self.cv_splits,
                "random_state": self.random_state,
            },
            "model_configs": self.model_configs,
            "retry_summary": self.retry_summary,
            "python_version": self.environment_info["python_version"],
            "key_packages": self.environment_info["key_packages"],
            "exported_dir": str(run_out_dir),
            "exported_files": {
                "best_model_pipeline": str(model_file),
                "cv_results": str(cv_results_file),
                "cv_folds": str(cv_folds_file),
                "model_comparison_cv": str(cv_comparison_file),
                "run_metrics": str(metrics_file),
                "confusion_matrix": str(cm_file),
                "environment": str(environment_file),
                "run_metadata": str(metadata_file),
            },
        }
        metadata_file.write_text(json.dumps(run_metadata_payload, indent=2), encoding="utf-8")

        self.run_output_dir = str(run_out_dir)
        self.exported_artifacts = run_metadata_payload["exported_files"]
        print(f"Exported run-scoped artifacts to: {run_out_dir}")
        self.next(self.end)

    @step
    def end(self):
        """Final step: Print a concise summary of the completed Metaflow run."""
        print("\n=== ChurnIQTrainFlow Completed ===")
        print(f"Flow / Run ID     : {current.flow_name} / {current.run_id}")
        print(f"Git Commit        : {self.git_commit or 'unavailable'}")
        print(f"Dataset SHA-256   : {self.dataset_sha256}")
        print(f"Selected Model    : {self.best_model_name}")
        print(
            f"Mean CV Metrics   : Recall={self.best_cv_metrics['mean_recall']:.4f} "
            f"(±{self.best_cv_metrics['std_recall']:.4f}), "
            f"F1={self.best_cv_metrics['mean_f1_score']:.4f}, "
            f"ROC-AUC={self.best_cv_metrics['mean_roc_auc']:.4f}"
        )
        print(
            f"Test Metrics*     : Recall={self.best_test_metrics['recall']:.4f}, "
            f"F1={self.best_test_metrics['f1_score']:.4f}, "
            f"ROC-AUC={self.best_test_metrics['roc_auc']:.4f}"
        )
        print("*Retrospective evaluation on historical designated test split.")
        print(f"Artifacts Dir     : {self.run_output_dir}")


if __name__ == "__main__":
    ChurnIQTrainFlow()
