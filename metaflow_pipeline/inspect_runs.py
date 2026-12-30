"""Historical run inspection utility using the Metaflow Client API.

Supports both current CV-selection runs (mean CV metrics + refit retrospective
test metrics + provenance) and earlier legacy runs gracefully.

Usage examples:
    python metaflow_pipeline/inspect_runs.py
    python metaflow_pipeline/inspect_runs.py --latest
    python metaflow_pipeline/inspect_runs.py --limit 10
    python metaflow_pipeline/inspect_runs.py --run-id <RUN_ID> --json
"""

from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Dict, List, Optional

DEFAULT_FLOW_NAME = "ChurnIQTrainFlow"


def _import_metaflow_client():
    """Import Metaflow Client API lazily so unit tests can mock it cleanly."""
    from metaflow import Flow, namespace
    from metaflow.exception import MetaflowNotFound

    return Flow, namespace, MetaflowNotFound


def _classify_run_status(run: Any) -> str:
    """Return a clear, honest status label for a Metaflow Run."""
    if getattr(run, "successful", False):
        return "SUCCESS"
    if not getattr(run, "finished", False):
        # Local Metaflow metadata leaves finished=False when a run halts before `end`
        return "INCOMPLETE"
    return "FAILED"


def _safe_run_data(run: Any) -> Any:
    """Safely access run.data even for failed, incomplete, or artifact-less runs."""
    try:
        return run.data
    except Exception:
        return None


def list_historical_runs(
    flow_name: str = DEFAULT_FLOW_NAME,
    limit: int = 10,
    include_all_namespaces: bool = True,
    flow_cls: Any = None,
    namespace_fn: Any = None,
) -> List[Dict[str, Any]]:
    """Query historical Metaflow runs using the Client API."""
    if limit < 1:
        raise ValueError(f"limit must be >= 1, got {limit}.")

    if flow_cls is None or namespace_fn is None:
        mf_flow, mf_ns, mf_not_found = _import_metaflow_client()
        flow_cls = flow_cls or mf_flow
        namespace_fn = namespace_fn or mf_ns
        not_found_errors: tuple = (mf_not_found, KeyError, LookupError)
    else:
        not_found_errors = (KeyError, LookupError)

    if include_all_namespaces:
        namespace_fn(None)

    try:
        flow = flow_cls(flow_name)
    except not_found_errors:
        return []

    summaries: List[Dict[str, Any]] = []
    for run in flow.runs():
        if len(summaries) >= limit:
            break

        status = _classify_run_status(run)
        entry: Dict[str, Any] = {
            "run_id": run.id,
            "pathspec": run.pathspec,
            "status": status,
            "successful": bool(getattr(run, "successful", False)),
            "finished": bool(getattr(run, "finished", False)),
            "created_at": str(getattr(run, "created_at", "")),
            "finished_at": str(run.finished_at) if getattr(run, "finished_at", None) else None,
            "selection_mode": None,
            "best_model_name": None,
            "cv_mean_recall": None,
            "test_recall": None,
            "test_f1": None,
            "test_roc_auc": None,
            "run_output_dir": None,
        }

        data = _safe_run_data(run) if entry["successful"] else None
        if data is not None:
            entry["best_model_name"] = getattr(data, "best_model_name", None)
            entry["run_output_dir"] = getattr(data, "run_output_dir", None)
            best_cv = getattr(data, "best_cv_metrics", None)
            best_test = getattr(data, "best_test_metrics", None) or getattr(
                data, "best_metrics", None
            )

            if isinstance(best_cv, dict):
                entry["selection_mode"] = f"{best_cv.get('n_splits', 5)}-fold CV"
                entry["cv_mean_recall"] = best_cv.get("mean_recall")
            elif entry["best_model_name"] is not None:
                entry["selection_mode"] = "legacy-test-split"

            if isinstance(best_test, dict):
                entry["test_recall"] = best_test.get("recall")
                entry["test_f1"] = best_test.get("f1_score")
                entry["test_roc_auc"] = best_test.get("roc_auc")

        summaries.append(entry)

    return summaries


def inspect_single_run(
    flow_name: str = DEFAULT_FLOW_NAME,
    run_id: Optional[str] = None,
    include_all_namespaces: bool = True,
    flow_cls: Any = None,
    namespace_fn: Any = None,
) -> Dict[str, Any]:
    """Inspect detailed step, task, CV, test, provenance, and artifact metadata."""
    if flow_cls is None or namespace_fn is None:
        mf_flow, mf_ns, mf_not_found = _import_metaflow_client()
        flow_cls = flow_cls or mf_flow
        namespace_fn = namespace_fn or mf_ns
        not_found_errors: tuple = (mf_not_found, KeyError, LookupError)
    else:
        not_found_errors = (KeyError, LookupError)

    if include_all_namespaces:
        namespace_fn(None)

    try:
        flow = flow_cls(flow_name)
    except not_found_errors as exc:
        raise LookupError(f"Flow '{flow_name}' was not found in local Metaflow metadata.") from exc

    if run_id is not None:
        try:
            run = flow[run_id]
        except not_found_errors as exc:
            raise LookupError(f"Run ID '{run_id}' was not found for flow '{flow_name}'.") from exc
    else:
        run = flow.latest_successful_run
        if run is None:
            raise LookupError(f"No successful run found for flow '{flow_name}'.")

    steps_info: List[Dict[str, Any]] = []
    for s in run.steps():
        tasks_info = []
        for t in s.tasks():
            try:
                artifact_names = sorted(a.id for a in t.artifacts)
            except Exception:
                artifact_names = []
            tasks_info.append(
                {
                    "task_id": t.id,
                    "pathspec": t.pathspec,
                    "successful": bool(getattr(t, "successful", False)),
                    "artifact_count": len(artifact_names),
                    "artifacts": artifact_names,
                }
            )
        steps_info.append(
            {
                "step_name": s.id,
                "task_count": len(tasks_info),
                "tasks": tasks_info,
            }
        )

    data = _safe_run_data(run)
    env_info = getattr(data, "environment_info", None) if data is not None else None
    return {
        "flow_name": flow_name,
        "run_id": run.id,
        "pathspec": run.pathspec,
        "status": _classify_run_status(run),
        "successful": bool(getattr(run, "successful", False)),
        "finished": bool(getattr(run, "finished", False)),
        "created_at": str(getattr(run, "created_at", "")),
        "finished_at": str(run.finished_at) if getattr(run, "finished_at", None) else None,
        "git_commit": getattr(data, "git_commit", None) if data is not None else None,
        "dataset_sha256": getattr(data, "dataset_sha256", None) if data is not None else None,
        "selection_criterion": (
            getattr(data, "selection_criterion", None) if data is not None else None
        ),
        "test_split_disclosure": (
            getattr(data, "test_split_disclosure", None) if data is not None else None
        ),
        "best_model_name": getattr(data, "best_model_name", None) if data is not None else None,
        "best_cv_metrics": getattr(data, "best_cv_metrics", None) if data is not None else None,
        "best_test_metrics": (
            (getattr(data, "best_test_metrics", None) or getattr(data, "best_metrics", None))
            if data is not None
            else None
        ),
        "cv_comparison_records": (
            getattr(data, "cv_comparison_records", None) if data is not None else None
        ),
        "legacy_comparison_records": (
            getattr(data, "comparison_records", None) if data is not None else None
        ),
        "retry_summary": getattr(data, "retry_summary", None) if data is not None else None,
        "split_info": getattr(data, "split_info", None) if data is not None else None,
        "raw_validation": getattr(data, "raw_validation", None) if data is not None else None,
        "run_output_dir": getattr(data, "run_output_dir", None) if data is not None else None,
        "exported_artifacts": (
            getattr(data, "exported_artifacts", None) if data is not None else None
        ),
        "key_packages": env_info.get("key_packages") if isinstance(env_info, dict) else None,
        "python_version": env_info.get("python_version") if isinstance(env_info, dict) else None,
        "steps": steps_info,
    }


def _print_runs_table(runs: List[Dict[str, Any]]) -> None:
    if not runs:
        print("No historical runs found.")
        return

    print(
        f"{'RUN ID':<18} {'STATUS':<12} {'MODE':<18} {'BEST MODEL':<30} "
        f"{'CV REC':<8} {'TST REC':<8} {'TST F1':<8}"
    )
    print("-" * 112)
    for r in runs:
        mode = r["selection_mode"] or "-"
        cv_rec = f"{r['cv_mean_recall']:.4f}" if r["cv_mean_recall"] is not None else "-"
        t_rec = f"{r['test_recall']:.4f}" if r["test_recall"] is not None else "-"
        t_f1 = f"{r['test_f1']:.4f}" if r["test_f1"] is not None else "-"
        print(
            f"{str(r['run_id']):<18} {r['status']:<12} {mode:<18} "
            f"{str(r['best_model_name'] or '-'):<30} "
            f"{cv_rec:<8} {t_rec:<8} {t_f1:<8}"
        )


def _print_single_run(detail: Dict[str, Any]) -> None:
    print(f"=== Run Details: {detail['pathspec']} ===")
    print(f"Status             : {detail['status']} (successful={detail['successful']})")
    print(f"Created / Finished : {detail['created_at']} -> {detail['finished_at']}")
    if detail.get("git_commit"):
        print(f"Git Commit         : {detail['git_commit']}")
    if detail.get("dataset_sha256"):
        print(f"Dataset SHA-256    : {detail['dataset_sha256']}")
    print(f"Selection Criterion: {detail['selection_criterion']}")
    print(f"Best Model         : {detail['best_model_name']}")
    if detail.get("best_cv_metrics"):
        cv = detail["best_cv_metrics"]
        print(
            f"Best CV Metrics    : Mean Recall={cv['mean_recall']:.4f} (±{cv['std_recall']:.4f}), "
            f"Mean F1={cv['mean_f1_score']:.4f} (±{cv['std_f1_score']:.4f}), "
            f"Mean ROC-AUC={cv['mean_roc_auc']:.4f} (±{cv['std_roc_auc']:.4f})"
        )
    if detail.get("best_test_metrics"):
        tm = detail["best_test_metrics"]
        print(
            f"Test Metrics*      : Recall={tm['recall']:.4f}, F1={tm['f1_score']:.4f}, "
            f"Precision={tm['precision']:.4f}, Accuracy={tm['accuracy']:.4f}, "
            f"ROC-AUC={tm['roc_auc']:.4f}, LogLoss={tm['log_loss']:.4f}"
        )
    if detail.get("test_split_disclosure"):
        print(f"Disclosure         : {detail['test_split_disclosure']}")
    if detail.get("run_output_dir"):
        print(f"Artifacts Dir      : {detail['run_output_dir']}")
    if detail.get("key_packages"):
        print(f"Python / Packages  : {detail['python_version']} | {detail['key_packages']}")
    if detail.get("retry_summary"):
        print(f"Retry Attempts     : {detail['retry_summary']}")

    print("\n--- Steps & Tasks ---")
    for s in detail["steps"]:
        print(f"  {s['step_name']} ({s['task_count']} task(s))")
        for t in s["tasks"]:
            print(f"    - {t['pathspec']} | ok={t['successful']} | artifacts={t['artifact_count']}")

    if detail.get("cv_comparison_records"):
        print("\n--- Stratified CV Comparison (Dev Split Only) ---")
        for row in detail["cv_comparison_records"]:
            print(
                f"  {row['model_name']:<30} "
                f"Recall={row['mean_recall']:.4f} (±{row['std_recall']:.4f}) | "
                f"F1={row['mean_f1_score']:.4f} | AUC={row['mean_roc_auc']:.4f} | "
                f"Prec={row['mean_precision']:.4f} | LogLoss={row['mean_log_loss']:.4f}"
            )
    elif detail.get("legacy_comparison_records"):
        print("\n--- Legacy Test-Split Comparison (Pre-CV Run) ---")
        for row in detail["legacy_comparison_records"]:
            print(
                f"  {row['model_name']:<30} "
                f"Recall={row['recall']:.4f} | F1={row['f1_score']:.4f} | "
                f"Prec={row['precision']:.4f} | AUC={row['roc_auc']:.4f}"
            )


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Inspect historical ChurnIQTrainFlow runs using the Metaflow Client API."
    )
    parser.add_argument("--flow-name", default=DEFAULT_FLOW_NAME, help="Metaflow Flow class name.")
    parser.add_argument("--limit", type=int, default=10, help="Maximum number of runs to list (>=1).")
    parser.add_argument("--run-id", default=None, help="Inspect a specific run ID in detail.")
    parser.add_argument(
        "--latest",
        action="store_true",
        help="Inspect the latest successful run in detail.",
    )
    parser.add_argument("--json", action="store_true", help="Output raw JSON instead of tables.")
    args = parser.parse_args(argv)

    if args.limit < 1:
        print(f"Error: --limit must be >= 1, got {args.limit}.", file=sys.stderr)
        return 2

    try:
        if args.run_id or args.latest:
            detail = inspect_single_run(flow_name=args.flow_name, run_id=args.run_id)
            if args.json:
                print(json.dumps(detail, indent=2, default=str))
            else:
                _print_single_run(detail)
        else:
            runs = list_historical_runs(flow_name=args.flow_name, limit=args.limit)
            if args.json:
                print(json.dumps(runs, indent=2, default=str))
            else:
                _print_runs_table(runs)
        return 0
    except (LookupError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
