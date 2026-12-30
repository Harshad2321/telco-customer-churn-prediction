# ChurnIQ — Metaflow ML Pipeline Integration (`metaflow_pipeline/`)

> **Project Status Disclaimer:** This is an **independent personal learning project** using **Metaflow** alongside my existing **ChurnIQ** repository. It is **not** an official upstream Metaflow contribution, does **not** modify `Netflix/metaflow`, and makes no claim of affiliation with, endorsement by, or selection into Google Summer of Code.

---

## Table of Contents

1. [Project Overview](#1-project-overview)
2. [Motivation for Integrating Metaflow](#2-motivation-for-integrating-metaflow)
3. [Workflow Architecture Diagram](#3-workflow-architecture-diagram)
4. [Dataset Explanation & Provenance](#4-dataset-explanation--provenance)
5. [Evaluation Methodology & Retrospective Disclosure](#5-evaluation-methodology--retrospective-disclosure)
6. [Cross-Validation Strategy](#6-cross-validation-strategy)
7. [Model-Selection Criteria](#7-model-selection-criteria)
8. [Verified Experiment Results](#8-verified-experiment-results)
9. [Docker Installation & Execution](#9-docker-installation--execution)
10. [Testing Instructions & Verified Counts](#10-testing-instructions--verified-counts)
11. [Artifact Structure](#11-artifact-structure)
12. [Historical Run Inspection (`inspect_runs.py`)](#12-historical-run-inspection-inspect_runspy)
13. [Retry & Resume Failure Recovery](#13-retry--resume-failure-recovery)
14. [Metaflow API Explanations](#14-metaflow-api-explanations)
15. [Known Limitations](#15-known-limitations)
16. [Reproducibility Instructions](#16-reproducibility-instructions)
17. [Future Improvements](#17-future-improvements)
18. [AI Assistance Disclosure](#18-ai-assistance-disclosure)

---

## 1. Project Overview

`metaflow_pipeline/` adds a self-contained, reproducible **Metaflow** training, cross-validation, artifact-management, and run-inspection workflow to **ChurnIQ** (`telco-customer-churn-prediction`) without modifying any existing backend (`backend/`), frontend (`frontend/`), analytical module (`src/`), dataset (`data/`), or production model (`models/telco_churn_pipeline.joblib`).

## 2. Motivation for Integrating Metaflow

ChurnIQ originally trained and compared models inside a Jupyter notebook. Wrapping the training pipeline in Metaflow brings:

- **Explicit DAG structure** with checkpointed steps and automatic input/output lineage.
- **Parallel model evaluation** across candidate algorithms using `foreach` fan-out.
- **Built-in failure recovery** via `@retry` for transient branch errors and `resume` for cloning completed upstream tasks.
- **Versioned artifacts and Client API inspection** for auditing historical experiments.

## 3. Workflow Architecture Diagram

```mermaid
flowchart TD
    S["start<br/>(Ingest, schema/duplicate validation,<br/>SHA-256 hash, git commit, env & disclosure)"] --> P["preprocess<br/>(clean_telco_data + stratified 80/20 dev/test split)"]
    P -->|"foreach='model_names'"| T1["train_model [0] @retry<br/>logistic_regression_baseline<br/>(5-fold CV on DEV only)"]
    P -->|"foreach='model_names'"| T2["train_model [1] @retry<br/>logistic_regression_balanced<br/>(5-fold CV on DEV only)"]
    P -->|"foreach='model_names'"| T3["train_model [2] @retry<br/>random_forest_balanced<br/>(5-fold CV on DEV only)"]
    P -->|"foreach='model_names'"| T4["train_model [3] @retry<br/>gradient_boosting<br/>(5-fold CV on DEV only)"]
    T1 --> J["join_models<br/>(Compare CV metrics; select winner by mean CV recall)"]
    T2 --> J
    T3 --> J
    T4 --> J
    J --> R["refit_and_evaluate<br/>(Refit ONLY winner on full dev;<br/>retrospective eval on historical test split)"]
    R --> A["persist_artifacts<br/>(Export 8 files to artifacts/<run_id>/ + .metaflow/)"]
    A --> E["end<br/>(Final summary & disclosure)"]
```

## 4. Dataset Explanation & Provenance

- **Dataset:** IBM Telco Customer Churn CSV (`data/WA_Fn-UseC_-Telco-Customer-Churn.csv`, mounted **read-only** in Docker).
- **Dimensions:** `7,043` rows × `21` original columns (`customerID`, `19` ML features, `Churn` target).
- **SHA-256 Hash:** `88be4b93fbe0cc83421af1c503794c97c342eca914c1576db7c276e61d61358a`
- **Data Quality:** `0` duplicate rows, `0` duplicate `customerID`s (enforced by default in `validate_raw_data`), `11` blank `TotalCharges` rows coerced to `NaN` via `src.data_cleaning.clean_telco_data(impute_total_charges=False)`.
- **Class Balance:** `26.54%` churn (`Yes`) vs. `73.46%` retained (`No`).

## 5. Evaluation Methodology & Retrospective Disclosure

> **IMPORTANT — Historical Test-Split Disclosure:**
> The designated 20% test split (`1,409` rows, `random_state=42`) matches the repository's historical notebook and backend split and **has already been examined** in prior ChurnIQ experiments (including earlier Metaflow run `1798637361087581`).
>
> It must **not** be described as a fresh, untouched, or independently unseen blind test set. Model selection uses stratified 5-fold cross-validation strictly on the 80% development split (`5,634` rows), so the final test-split numbers reported below represent a **retrospective evaluation** until genuinely new customer data is collected.

## 6. Cross-Validation Strategy

- **Outer Split:** Reproducible stratified 80/20 split (`5,634` dev / `1,409` designated test, `random_state=42`).
- **Inner CV:** `StratifiedKFold(n_splits=5, shuffle=True, random_state=42)` executed strictly on `(X_dev, y_dev)`.
- **Leakage Prevention:** Every fold instantiates a fresh scikit-learn `Pipeline` (`ColumnTransformer` with `SimpleImputer(strategy="median")` + `StandardScaler()` for 4 numeric features; `SimpleImputer(strategy="most_frequent")` + `OneHotEncoder(handle_unknown="ignore")` for 15 categorical features). Missing `TotalCharges` values are imputed **only** inside each fold's training set.
- **No Test-Set Selection:** Neither `train_model` nor `join_models` evaluates on `X_test`/`y_test`.

## 7. Model-Selection Criteria

In churn retention, missing an actual churner (False Negative) carries higher recurring-revenue cost than contacting a retained subscriber (False Positive). Candidate models are ranked strictly on development-data cross-validation metrics:

1. **Primary:** Highest **mean 5-fold CV churn-class recall (`pos_label=1`)**.
2. **Tie-breaker 1:** Highest **mean 5-fold CV F1-score**.
3. **Tie-breaker 2:** Highest **mean 5-fold CV ROC-AUC**.

`select_best_model_by_cv` reads only `cv_metrics` and ignores any test-set keys. Only the single winning candidate is refit on all `5,634` development rows.

## 8. Verified Experiment Results

### A. 5-Fold Stratified CV Comparison (Development Split Only, `n = 5,634`)

Verified from Docker run **`1798638446213162`** (`Git commit d6617a30cb7f31a4d17274358a587706d9d58ed7`, `Metaflow 2.19.41`, `Python 3.12.16`):

| Model | Mean CV Recall | Std | Mean CV F1 | Mean CV ROC-AUC | Mean CV Precision | Mean CV Accuracy | Mean CV Log Loss | CV Time | Selected |
|---|---:|---:|---:|---:|---:|---:|---:|---:|:---:|
| **`logistic_regression_balanced`** | **0.8013** | ±0.0424 | 0.6279 | 0.8460 | 0.5165 | 0.7481 | 0.4909 | 1.16s | **YES** |
| `random_forest_balanced` | 0.7605 | ±0.0310 | **0.6339** | 0.8432 | 0.5436 | 0.7670 | 0.4720 | 3.87s | — |
| `logistic_regression_baseline` | 0.5431 | ±0.0460 | 0.5923 | 0.8462 | 0.6529 | 0.8021 | 0.4167 | 1.22s | — |
| `gradient_boosting` | 0.5251 | ±0.0290 | 0.5870 | **0.8494** | **0.6659** | **0.8041** | **0.4120** | 4.35s | — |

### B. Single-Model Refit & Retrospective Evaluation (`n = 1,409`)

Only **`logistic_regression_balanced`** was refit on all `5,634` development rows (`0.07s`) and evaluated retrospectively on the designated historical test split:

- **Recall:** `0.7834` | **F1-Score:** `0.6136` | **Precision:** `0.5043`
- **ROC-AUC:** `0.8413` | **Accuracy:** `0.7381` | **Log Loss:** `0.4969`
- **Confusion Matrix:** `TN = 747`, `FP = 288`, `FN = 81`, `TP = 293` (`total = 1,409`)

> **Why this differs from ChurnIQ's existing backend model:** The original notebook selected **Tuned Random Forest** for highest **F1 (`0.6243`)**. This Metaflow pipeline selects by **mean CV recall**, choosing **`logistic_regression_balanced` (`0.8013` CV recall vs. `0.7605`)**.

## 9. Docker Installation & Execution

Metaflow's local runner uses POSIX process/file semantics, so Docker (`python:3.12-slim`) is the supported execution environment on Windows.

- Runs as dedicated **non-root user** `churniq`.
- Mounts `../data` **read-only** (`:ro`).
- Persists `.metaflow/` and `metaflow_pipeline/artifacts/` on host volumes after container removal.
- Forwards `GIT_COMMIT_SHA` when supplied.

```bash
# 1. Build the pipeline image
docker compose -f metaflow_pipeline/docker-compose.yml build

# 2. Run the standard 5-fold CV training workflow (with host git SHA)
GIT_COMMIT_SHA=$(git rev-parse HEAD) docker compose -f metaflow_pipeline/docker-compose.yml run --rm metaflow-pipeline

# PowerShell equivalent:
$env:GIT_COMMIT_SHA = (git rev-parse HEAD); docker compose -f metaflow_pipeline/docker-compose.yml run --rm metaflow-pipeline

# 3. Inspect historical runs & latest completed run
docker compose -f metaflow_pipeline/docker-compose.yml run --rm metaflow-inspect python metaflow_pipeline/inspect_runs.py --limit 10
docker compose -f metaflow_pipeline/docker-compose.yml run --rm metaflow-inspect

# 4. Run unit & DAG tests inside Docker
docker compose -f metaflow_pipeline/docker-compose.yml run --rm metaflow-tests
```

## 10. Testing Instructions & Verified Counts

```bash
# Inside Docker (includes Metaflow DAG import test)
docker compose -f metaflow_pipeline/docker-compose.yml run --rm metaflow-tests

# On host (runs existing backend regression tests + pipeline unit tests)
pytest backend/tests/test_api.py metaflow_pipeline/tests/test_pipeline.py -v
```

| Test Run | Environment | Passed | Failed | Skipped | Duration |
|---|---|---:|---:|---:|---:|
| `metaflow-tests` (`test_pipeline.py`) | Docker (`python:3.12.16`, `metaflow 2.19.41`) | **28** | 0 | 0 | 2.59s |
| `backend/tests/test_api.py` + `test_pipeline.py` | Host Windows (`python 3.12.10`) | **36** | 0 | 1* | 6.56s |

*\*`test_metaflow_flow_imports_and_declares_v2_steps` skips cleanly on the host when `metaflow` is not installed outside Docker.*

## 11. Artifact Structure

Every run writes into its own isolated directory **`metaflow_pipeline/artifacts/<run_id>/`** (gitignored; never overwrites prior runs):

| File | Contents |
|---|---|
| `best_model_pipeline.joblib` | Fitted winning scikit-learn `Pipeline` (preprocessor + classifier) |
| `cv_results.json` | Detailed CV summary, criterion, per-model and per-fold metrics |
| `cv_folds.csv` | Tabular per-fold metrics across all 4 models (`20` rows for 5-fold CV) |
| `model_comparison_cv.csv` | Ranked CV comparison CSV sorted by mean recall → F1 → ROC-AUC |
| `run_metrics.json` | Final retrospective evaluation metrics, CV winner summary, model params, disclosure, retry counts |
| `confusion_matrix.json` | Confusion matrix array, labels, counts (`tn`, `fp`, `fn`, `tp`), and sample total |
| `environment.json` | Python version, platform, key package versions, and full installed package list |
| `run_metadata.json` | Run ID, timestamps, Git commit, dataset path/SHA-256/shape, split info, parameters, model configs, exported paths |

## 12. Historical Run Inspection (`inspect_runs.py`)

Uses Metaflow's local Client API (no cloud infrastructure required). Handles no prior runs, unknown flow/run IDs (`exit 2`), invalid `--limit` (`exit 2`), incomplete/failed runs (`INCOMPLETE` / `FAILED`), and missing artifacts defensively.

```bash
# List recent runs
docker compose -f metaflow_pipeline/docker-compose.yml run --rm metaflow-inspect python metaflow_pipeline/inspect_runs.py --limit 10

# Inspect latest successful run
docker compose -f metaflow_pipeline/docker-compose.yml run --rm metaflow-inspect

# Inspect a specific run ID as JSON
docker compose -f metaflow_pipeline/docker-compose.yml run --rm metaflow-inspect python metaflow_pipeline/inspect_runs.py --run-id 1798638446213162 --json
```

Actual verified listing output:

```text
RUN ID             STATUS       MODE               BEST MODEL                     CV REC   TST REC  TST F1  
----------------------------------------------------------------------------------------------------------------
1798638446213162   SUCCESS      5-fold CV          logistic_regression_balanced   0.8013   0.7834   0.6136  
1798637981825641   SUCCESS      5-fold CV          logistic_regression_balanced   0.8013   0.7834   0.6136  
1798637959194460   INCOMPLETE   -                  -                              -        -        -       
1798637923276665   SUCCESS      5-fold CV          logistic_regression_balanced   0.8013   0.7834   0.6136  
1798637895119467   SUCCESS      5-fold CV          logistic_regression_balanced   0.8013   0.7834   0.6136  
1798637361087581   SUCCESS      legacy-test-split  logistic_regression_balanced   -        0.7834   0.6136  
```

Unknown run ID check:
```text
Error: Run ID 'nonexistent-id' was not found for flow 'ChurnIQTrainFlow'.
INVALID_EXIT=2
```

## 13. Retry & Resume Failure Recovery

Normal runs never trigger failures. Both hooks are gated behind explicit environment variables:

### A. Transient Failure Recovery (`@retry`)
```bash
docker compose -f metaflow_pipeline/docker-compose.yml run --rm \
  -e CHURNIQ_SIMULATE_TRANSIENT_FAILURE=random_forest_balanced \
  metaflow-pipeline
```
- Verified run **`1798637923276665`**: `train_model/5 (pid 109)` failed on `attempt=0`; sibling branches continued unaffected; Metaflow automatically retried `train_model/5 (pid 239)` on `attempt=1`, succeeded in `3.07s`, and exited `0`.

### B. Hard Failure & Step Reuse (`resume`)
```bash
# Step 1 — Fail cleanly in refit_and_evaluate after CV & join_models complete
docker compose -f metaflow_pipeline/docker-compose.yml run --rm \
  -e CHURNIQ_SIMULATE_REFIT_FAILURE=1 \
  metaflow-pipeline

# Step 2 — Resume with env var unset (reuses all 7 completed upstream tasks)
docker compose -f metaflow_pipeline/docker-compose.yml run --rm metaflow-pipeline \
  python metaflow_pipeline/churn_flow.py resume --origin-run-id 1798637959194460
```
- Verified halted run **`1798637959194460`** (exit `1`, halted at `refit_and_evaluate (task-id 8)`).
- Verified resumed run **`1798637981825641`** (exit `0`, ~7s): cloned `start`, `preprocess`, all 4 `train_model` branches, and `join_models` directly from `1798637959194460`, running only `refit_and_evaluate` → `persist_artifacts` → `end`.

## 14. Metaflow API Explanations

| API | Role in `ChurnIQTrainFlow` / `inspect_runs.py` |
|---|---|
| `FlowSpec` | Base class turning `ChurnIQTrainFlow` into a versioned DAG with built-in CLI (`run`, `resume`, `show`, `logs`). |
| `@step` | Marks each DAG node as a checkpointed execution boundary whose attributes are persisted automatically. |
| `Parameter` | Declares typed runtime arguments (`data_path`, `test_size`, `cv_splits`, `random_state`, `output_dir`) saved for reproducibility. |
| `self.next(self.train_model, foreach="model_names")` | Fan-out parallelism: launches one isolated task process per candidate model. |
| `self.input` | Exposes the branch's assigned item inside `train_model` (e.g., `"random_forest_balanced"`). |
| `@retry(times=1, minutes_between_retries=0)` | Automatically retries transient task failures once and exposes `current.retry_count`. |
| `join_models(self, inputs)` & `self.merge_artifacts(inputs, include=[...])` | Fan-in barrier reading branch metrics and explicitly propagating only shared immutable parent artifacts across the join (avoiding collisions on branch-specific attributes). |
| `current` | Runtime metadata singleton (`flow_name`, `run_id`, `retry_count`) used for provenance and run-ID-scoped output paths. |
| `resume --origin-run-id <ID>` | Clones completed upstream tasks from a failed run and executes only remaining/failed steps. |
| `namespace(None)`, `Flow`, `Run`, `Step`, `Task` | Local Client API hierarchy used by `inspect_runs.py` to query runs, parallel task counts, and artifacts. |

## 15. Known Limitations

1. **Historical test split is not blind:** The `1,409`-row test split has been inspected in prior repository runs; metrics are retrospective benchmarks.
2. **Local datastore only:** Uses `.metaflow/` on local disk rather than S3/GCS or a remote Metaflow metadata service.
3. **Single-machine parallelism:** `foreach` executes parallel local OS processes in Docker rather than Kubernetes/AWS Batch pods.
4. **Fixed hyperparameters & 0.50 threshold:** Candidate models use fixed, representative configurations without nested hyperparameter tuning or cost-sensitive threshold optimization.
5. **Docker dependency installation:** `Dockerfile` currently installs from `requirements.txt` while exact versions are captured in `requirements.lock` and per-run `environment.json`.

## 16. Reproducibility Instructions

1. Check out commit/branch `feature/metaflow-integration`.
2. Exact pinned dependency versions from the Docker image are recorded in [requirements.lock](requirements.lock) (`Python 3.12.16`, `metaflow==2.19.41`, `scikit-learn==1.10.0`, `pandas==2.3.3`, `numpy==2.6.0`, `scipy==1.18.1`, `joblib==1.6.0`, `pytest==9.2.0`).
3. Confirm dataset SHA-256 equals `88be4b93fbe0cc83421af1c503794c97c342eca914c1576db7c276e61d61358a`.
4. Run the Docker build, training, inspector, and test commands in Sections 9–10.

## 17. Future Improvements

- Switch `Dockerfile` to install directly from `requirements.lock` (verified with hashes).
- Add nested CV hyperparameter tuning and cost-sensitive decision-threshold optimization.
- Add probability calibration curves and per-feature permutation importance artifacts.
- Support optional Metaflow `@card` HTML reports and remote metadata/S3 backends.
- Evaluate on a genuinely fresh, time-split or newly collected subscriber cohort.

## 18. AI Assistance Disclosure

Portions of the implementation, test scaffolding, Docker configuration, and documentation for this standalone `metaflow_pipeline/` learning integration were developed with AI coding-assistant support under my direction and review. All pipeline executions, retry/resume recoveries, Client API inspections, and test results reported in this document were actually executed and verified in this repository's local Docker and host environments.
