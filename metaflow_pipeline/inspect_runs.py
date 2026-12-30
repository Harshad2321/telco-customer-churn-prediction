"""Historical run inspection utility using the Metaflow Client API.

Supports both the current CV-selection runs (mean CV metrics + refit test metrics)
and earlier baseline runs (e.g. run 1798637361087581) gracefully.

Usage examples:
    python metaflow_pipeline/inspect_runs.py
    python metaflow_pipeline/inspect_runs.py --latest
    python metaflow_pipeline/inspect_runs.py --limit 10
    python metaflow_pipeline/inspect_runs.py --run-id <RUN_ID> --json
"""

from __future__ import annotations

import argparse
import json
from typing import Any, Dict, List, Optional

from metaflow import Flow, namespace

DEFAULT_FLOW_NAME = "ChurnIQTrainFlow"


def list_historical_runs(
    flow_name: str = DEFAULT_FLOW_NAME,
    limit: int = 10,
    include_all_namespaces: bool = True,
) -> List[Dict[str, Any]]:
    """Query historical Metaflow runs using the Client API."""
    if include_all_namespaces:
        namespace(None)

    flow = Flow(flow_name)
    summaries: List[Dict[str, Any]] = []

    for run in flow.runs():
        if len(summaries) >= limit:
            break

        entry: Dict[str, Any] = {
            "run_id": run.id,
            "pathspec": run.pathspec,
            "successful": bool(run.successful),
            "finished": bool(run.finished),
            "created_at": str(run.created_at),
            "finished_at": str(run.finished_at) if run.finished_at else None,
            "selection_mode": None,
            "best_model_name": None,
            "cv_mean_recall": None,
            "test_recall": None,
            "test_f1": None,
            "test_roc_auc": None,
            "run_output_dir": None,
        }

        if run.successful and run.data is not None:
            data = run.data
            entry["best_model_name"] = getattr(data, "best_model_name", None)
            entry["run_output_dir"] = getattr(data, "run_output_dir", None)
            best_cv = getattr(data, "best_cv_metrics", None)
            best_test = getattr(data, "best_test_metrics", None) or getattr(
                data, "best_metrics", None
            )

            if isinstance(best_cv, dict):
                entry["selection_mode"] = f"{best_cv.get('n_splits', 5)}-fold CV"
                entry["cv_mean_recall"] = best_cv.get("mean_recall")
            else:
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
) -> Dict[str, Any]:
    """Inspect detailed step, task, CV, test, and artifact metadata for one run."""
    if include_all_namespaces:
        namespace(None)

    flow = Flow(flow_name)
    run = flow[run_id] if run_id else flow.latest_successful_run
    if run is None:
        raise LookupError(f"No successful run found for flow '{flow_name}'.")

    steps_info: List[Dict[str, Any]] = []
    for s in run.steps():
        tasks_info = []
        for t in s.tasks():
            artifact_names = sorted(a.id for a in t.artifacts)
            tasks_info.append(
                {
                    "task_id": t.id,
                    "pathspec": t.pathspec,
                    "successful": bool(t.successful),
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

    data = run.data
    env_info = getattr(data, "environment_info", None)
    return {
        "flow_name": flow_name,
        "run_id": run.id,
        "pathspec": run.pathspec,
        "successful": bool(run.successful),
        "created_at": str(run.created_at),
        "finished_at": str(run.finished_at) if run.finished_at else None,
        "selection_criterion": getattr(data, "selection_criterion", None),
        "test_split_disclosure": getattr(data, "test_split_disclosure", None),
        "best_model_name": getattr(data, "best_model_name", None),
        "best_cv_metrics": getattr(data, "best_cv_metrics", None),
        "best_test_metrics": getattr(data, "best_test_metrics", None)
        or getattr(data, "best_metrics", None),
        "cv_comparison_records": getattr(data, "cv_comparison_records", None),
        "legacy_comparison_records": getattr(data, "comparison_records", None),
        "retry_summary": getattr(data, "retry_summary", None),
        "split_info": getattr(data, "split_info", None),
        "raw_validation": getattr(data, "raw_validation", None),
        "run_output_dir": getattr(data, "run_output_dir", None),
        "exported_artifacts": getattr(data, "exported_artifacts", None),
        "key_packages": env_info.get("key_packages") if isinstance(env_info, dict) else None,
        "python_version": env_info.get("python_version") if isinstance(env_info, dict) else None,
        "steps": steps_info,
    }


def _print_runs_table(runs: List[Dict[str, Any]]) -> None:
    if not runs:
        print("No historical runs found.")
        return

    print(
        f"{'RUN ID':<18} {'STATUS':<8} {'MODE':<18} {'BEST MODEL':<30} "
        f"{'CV REC':<8} {'TST REC':<8} {'TST F1':<8}"
    )
    print("-" * 108)
    for r in runs:
        status = "SUCCESS" if r["successful"] else ("RUNNING" if not r["finished"] else "FAILED")
        mode = r["selection_mode"] or "-"
        cv_rec = f"{r['cv_mean_recall']:.4f}" if r["cv_mean_recall"] is not None else "-"
        t_rec = f"{r['test_recall']:.4f}" if r["test_recall"] is not None else "-"
        t_f1 = f"{r['test_f1']:.4f}" if r["test_f1"] is not None else "-"
        print(
            f"{str(r['run_id']):<18} {status:<8} {mode:<18} {str(r['best_model_name'] or '-'):<30} "
            f"{cv_rec:<8} {t_rec:<8} {t_f1:<8}"
        )


def _print_single_run(detail: Dict[str, Any]) -> None:
    print(f"=== Run Details: {detail['pathspec']} ===")
    print(f"Successful         : {detail['successful']}")
    print(f"Created / Finished : {detail['created_at']} -> {detail['finished_at']}")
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


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Inspect historical ChurnIQTrainFlow runs using the Metaflow Client API."
    )
    parser.add_argument("--flow-name", default=DEFAULT_FLOW_NAME, help="Metaflow Flow class name.")
    parser.add_argument("--limit", type=int, default=10, help="Maximum number of runs to list.")
    parser.add_argument("--run-id", default=None, help="Inspect a specific run ID in detail.")
    parser.add_argument(
        "--latest",
        action="store_true",
        help="Inspect the latest successful run in detail.",
    )
    parser.add_argument("--json", action="store_true", help="Output raw JSON instead of tables.")
    args = parser.parse_args()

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


if __name__ == "__main__":
    main()
