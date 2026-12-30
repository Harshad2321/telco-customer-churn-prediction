# ChurnIQ — Metaflow Integration (`metaflow_pipeline/`)

A standalone, reproducible **Metaflow** pipeline for **ChurnIQ** using **stratified 5-fold cross-validation on development data** for model selection, **single-model refit** on full development data, **run-ID-scoped artifact storage**, **exact dependency locking**, and verified **`@retry` / `resume`** recovery inside Docker.

> **Non-Destructive Guarantee:** All existing backend (`backend/`), frontend (`frontend/`), analytics (`src/`), datasets (`data/`), production model (`models/telco_churn_pipeline.joblib`), notebooks, outputs, reports, and tests are preserved unchanged.

---

## Methodological Disclosure (Historical Test Split)

> **IMPORTANT:** The designated 20% test split (`1,409` rows, `random_state=42`) matches the repository's historical notebook/backend split and **has already been examined** in prior ChurnIQ experiments (including the earlier Metaflow run `1798637361087581`).
>
> - Model selection in this pipeline is performed **strictly** via stratified 5-fold cross-validation on the 80% development split (`5,634` rows). Neither `join_models` nor `train_model` uses the test split.
> - Only the single CV-selected winning model is refit on all `5,634` development rows and evaluated on the designated `1,409`-row test split.
> - Even so, those test-split numbers are **historical benchmark estimates** — they must **not** be presented as a fresh, untouched blind test set until new, unseen customer data is collected.

---

## 1. Architecture Overview

```mermaid
flowchart TD
    S["start<br/>(Ingest, validate, capture env & disclosure)"] --> P["preprocess<br/>(clean_telco_data + Stratified 80/20 Dev/Test Split)"]
    P -->|"foreach='model_names'"| T1["train_model [0] @retry<br/>logistic_regression_baseline<br/>(5-fold CV on DEV only)"]
    P -->|"foreach='model_names'"| T2["train_model [1] @retry<br/>logistic_regression_balanced<br/>(5-fold CV on DEV only)"]
    P -->|"foreach='model_names'"| T3["train_model [2] @retry<br/>random_forest_balanced<br/>(5-fold CV on DEV only)"]
    P -->|"foreach='model_names'"| T4["train_model [3] @retry<br/>gradient_boosting<br/>(5-fold CV on DEV only)"]
    T1 --> J["join_models<br/>(Compare CV, select winner by mean CV recall)"]
    T2 --> J
    T3 --> J
    T4 --> J
    J --> R["refit_and_evaluate<br/>(Refit ONLY winner on full dev; eval on historical test split)"]
    R --> A["persist_artifacts<br/>(Export to artifacts/<run_id>/ + Metaflow datastore)"]
    A --> E["end<br/>(Final summary & disclosure)"]
```

### Selection Criterion
Models are ranked strictly on the 80% development split (`5,634` rows) using **stratified 5-fold cross-validation** (`StratifiedKFold(n_splits=5, shuffle=True, random_state=42)`):
1. **Primary:** Highest **mean CV churn-class recall** (`pos_label=1`).
2. **Tie-breaker 1:** Highest **mean CV F1-score**.
3. **Tie-breaker 2:** Highest **mean CV ROC-AUC**.

A fresh preprocessing + classifier `Pipeline` (`SimpleImputer` + `StandardScaler` / `OneHotEncoder`) is fit **inside every fold**, so imputation and scaling never leak across folds.

---

## 2. Directory Structure

```text
metaflow_pipeline/
├── __init__.py
├── data_utils.py             # Ingestion, validation, CV, splitting, disclosure, env capture, run-ID dirs
├── models_config.py          # Candidate model registry (4 isolated sklearn Pipeline factories)
├── churn_flow.py             # ChurnIQTrainFlow DAG (CV selection + single-model refit + @retry/resume hooks)
├── inspect_runs.py           # Historical run inspector using Metaflow Client API (supports v1 & v2 runs)
├── Dockerfile                # Python 3.12-slim Linux image (non-root user 'churniq')
├── docker-compose.yml        # Services: metaflow-pipeline, metaflow-inspect, metaflow-tests
├── .dockerignore
├── requirements.txt          # Direct dependency ranges
├── requirements.lock         # Exact pinned `pip freeze` snapshot from the Docker image
├── artifacts/
│   ├── <legacy v1 files>     # Left untouched from initial run 1798637361087581
│   ├── 1798637895119467/     # Normal 5-fold CV run
│   ├── 1798637923276665/     # Controlled @retry recovery run
│   └── 1798637981825641/     # Resumed run cloned from failed run 1798637959194460
├── tests/
│   ├── __init__.py
│   └── test_pipeline.py      # 19 unit & DAG-structure tests
└── README.md
```

Each new run writes into its own isolated directory `metaflow_pipeline/artifacts/<run_id>/`:
- `best_model_pipeline.joblib` — Refit winning scikit-learn `Pipeline`.
- `run_metrics.json` — Selection criterion, disclosure flag/text, CV summary, test metrics, retry counts.
- `model_comparison_cv.csv` — Ranked 5-fold CV comparison table.
- `cv_folds.csv` — Per-fold metrics for all 4 models (20 rows total).
- `environment.json` — Exact Python version, OS platform, and all installed package versions.
- `run_metadata.json` — Validation report, split metadata, parameters, timestamps, and artifact paths.

---

## 3. Exact Reproducibility — Pinned Environment

Captured directly from `churniq-metaflow:latest` and stored in [requirements.lock](requirements.lock) as well as every run's `environment.json`:

- **Python:** `3.12.16`
- **Core Packages:** `metaflow==2.19.41`, `scikit-learn==1.10.0`, `pandas==2.3.3`, `numpy==2.6.0`, `scipy==1.18.1`, `joblib==1.6.0`, `pytest==9.2.0`

---

## 4. Verified Results (Actual Docker Executions)

### A. Stratified 5-Fold CV Comparison (Development Split Only, `n = 5,634`)
From completed runs `1798637895119467`, `1798637923276665` (`@retry`), and `1798637981825641` (`resume`):

| Model | Mean CV Recall | Std | Mean CV F1 | Mean CV ROC-AUC | Mean CV Precision | Mean CV Log Loss | Selected |
|---|---:|---:|---:|---:|---:|---:|:---:|
| **`logistic_regression_balanced`** | **0.8013** | ±0.0424 | 0.6279 | 0.8460 | 0.5165 | 0.4909 | **YES** |
| `random_forest_balanced` | 0.7605 | ±0.0310 | **0.6339** | 0.8432 | 0.5436 | 0.4720 | — |
| `logistic_regression_baseline` | 0.5431 | ±0.0460 | 0.5923 | 0.8462 | 0.6529 | 0.4167 | — |
| `gradient_boosting` | 0.5251 | ±0.0290 | 0.5870 | **0.8494** | **0.6659** | **0.4120** | — |

### B. Single-Model Refit & Designated Historical Test Split (`n = 1,409`)
Only **`logistic_regression_balanced`** was refit on all `5,634` development rows and evaluated on the designated historical test split:

- **Recall:** `0.7834`
- **F1-Score:** `0.6136`
- **Precision:** `0.5043`
- **ROC-AUC:** `0.8413`
- **Accuracy:** `0.7381`
- **Log Loss:** `0.4969`

*(Reminder: this designated test split has already been examined in prior repository experiments and is **not** a fresh, untouched blind test set.)*

---

## 5. Controlled Failure & Recovery Demonstrations

### A. Automatic Transient Recovery with `@retry(times=1, minutes_between_retries=0)`
Command:
```bash
docker compose -f metaflow_pipeline/docker-compose.yml run --rm \
  -e CHURNIQ_SIMULATE_TRANSIENT_FAILURE=random_forest_balanced \
  metaflow-pipeline
```
Actual outcome (`run-id 1798637923276665`, exit code `0`):
- `train_model/5 (pid 109)` (`random_forest_balanced`) **failed** on `attempt=0` with a simulated `RuntimeError`.
- The other 3 parallel branches (`train_model/3`, `train_model/4`, `train_model/6`) completed normally on `attempt=0`.
- Metaflow automatically restarted `train_model/5 (pid 239)` (`Task is starting (retry).`).
- `random_forest_balanced` succeeded on `attempt=1` in `3.07s` with identical CV metrics (`Recall=0.7605`, `F1=0.6339`, `AUC=0.8432`).
- Artifacts exported to `metaflow_pipeline/artifacts/1798637923276665/`.

### B. Hard Failure & Step Reuse with `resume`
1. **Trigger controlled failure** in `refit_and_evaluate` (after all 4 CV branches & `join_models` finish):
   ```bash
   docker compose -f metaflow_pipeline/docker-compose.yml run --rm \
     -e CHURNIQ_SIMULATE_REFIT_FAILURE=1 \
     metaflow-pipeline
   ```
   Actual outcome (`run-id 1798637959194460`, exit code `1`):
   - `start`, `preprocess`, all 4 `train_model` tasks, and `join_models` succeeded.
   - `refit_and_evaluate (task-id 8)` failed with `RuntimeError`.

2. **Resume without recomputing CV** (env var unset):
   ```bash
   docker compose -f metaflow_pipeline/docker-compose.yml run --rm metaflow-pipeline \
     python metaflow_pipeline/churn_flow.py resume --origin-run-id 1798637959194460
   ```
   Actual outcome (`run-id 1798637981825641`, exit code `0`, ~7 seconds):
   - Metaflow **cloned** all 7 completed upstream tasks (`start`, `preprocess`, 4× `train_model`, `join_models`) directly from `1798637959194460`.
   - Executed **only** `refit_and_evaluate` → `persist_artifacts` → `end`.
   - Produced identical metrics and isolated artifacts in `metaflow_pipeline/artifacts/1798637981825641/`.

---

## 6. Historical Run Listing (Client API)

Actual output from `docker compose -f metaflow_pipeline/docker-compose.yml run --rm metaflow-inspect python metaflow_pipeline/inspect_runs.py --limit 10`:

```text
RUN ID             STATUS   MODE               BEST MODEL                     CV REC   TST REC  TST F1  
------------------------------------------------------------------------------------------------------------
1798637981825641   SUCCESS  5-fold CV          logistic_regression_balanced   0.8013   0.7834   0.6136  
1798637959194460   RUNNING  -                  -                              -        -        -       
1798637923276665   SUCCESS  5-fold CV          logistic_regression_balanced   0.8013   0.7834   0.6136  
1798637895119467   SUCCESS  5-fold CV          logistic_regression_balanced   0.8013   0.7834   0.6136  
1798637361087581   SUCCESS  legacy-test-split  logistic_regression_balanced   -        0.7834   0.6136  
```

*(Note: Metaflow's local metadata backend reports failed runs whose `end` step never executed as `finished=False`, shown as `RUNNING` by the generic status line above — `1798637959194460` is the intentionally halted run that was resumed by `1798637981825641`.)*

---

## 7. Quick Start & Testing Commands

```bash
# Build image
docker compose -f metaflow_pipeline/docker-compose.yml build

# Run full 5-fold CV pipeline (writes to artifacts/<run_id>/)
docker compose -f metaflow_pipeline/docker-compose.yml run --rm metaflow-pipeline

# List runs / inspect latest successful run via Client API
docker compose -f metaflow_pipeline/docker-compose.yml run --rm metaflow-inspect python metaflow_pipeline/inspect_runs.py --limit 10
docker compose -f metaflow_pipeline/docker-compose.yml run --rm metaflow-inspect

# Run unit tests inside Docker (19 passed)
docker compose -f metaflow_pipeline/docker-compose.yml run --rm metaflow-tests

# Run existing backend + host pipeline tests (27 passed, 1 skipped)
pytest backend/tests/test_api.py metaflow_pipeline/tests/test_pipeline.py -v
```

### Verified Test Results
| Suite | Environment | Result |
|---|---|---|
| `metaflow_pipeline/tests/test_pipeline.py` | Docker (`python:3.12-slim`, `metaflow==2.19.41`) | **19 passed** (1.91s) |
| `backend/tests/test_api.py` + `metaflow_pipeline/tests/test_pipeline.py` | Host Windows (`python 3.12.10`) | **27 passed, 1 skipped** (6.56s) |

---

## 8. Metaflow APIs Used (For Independent Defense)

| Metaflow API | Purpose in This Pipeline |
|---|---|
| `FlowSpec` & `@step` | Defines the DAG class and checkpointed steps (`start`, `preprocess`, `train_model`, `join_models`, `refit_and_evaluate`, `persist_artifacts`, `end`). |
| `Parameter` | Declares typed runtime inputs (`data_path`, `test_size`, `cv_splits`, `random_state`, `output_dir`) saved automatically with each run. |
| `self.next(self.train_model, foreach="model_names")` & `self.input` | Runs 5-fold CV for all 4 candidate models in parallel isolated processes. |
| `@retry(times=1, minutes_between_retries=0)` | Automatically retries a failing `train_model` branch once; exposes `current.retry_count`. |
| `join_models(self, inputs)` & `self.merge_artifacts(inputs, include=[...])` | Joins parallel CV branches and propagates shared immutable artifacts (`X_dev`, `y_dev`, `X_test`, `y_test`, `environment_info`, disclosure, etc.). |
| `current` (`flow_name`, `run_id`, `retry_count`) | Provides runtime IDs for run-scoped artifact paths (`artifacts/<run_id>/`) and retry auditing. |
| `resume --origin-run-id <RUN_ID>` | Clones all previously completed upstream tasks and executes only failed/downstream steps. |
| `namespace(None)`, `Flow`, `Run`, `Step`, `Task` | Client API hierarchy powering `inspect_runs.py` to list and audit historical runs. |
