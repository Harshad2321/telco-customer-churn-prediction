# ChurnIQ

**Telecom Customer Intelligence, Revenue Exposure & Retention Platform**

Turn telecom subscriber data into statistically validated churn diagnostics, calibrated risk predictions, and scenario-tested retention strategies.

---

## Table of Contents

1. [Business Problem & Product Overview](#1-business-problem--product-overview)
2. [Screenshots](#2-screenshots)
3. [Real Dataset & Data Provenance](#3-real-dataset--data-provenance)
4. [Actual Business & Revenue Results](#4-actual-business--revenue-results)
5. [Statistical & Segmentation Methodology](#5-statistical--segmentation-methodology)
6. [Machine Learning Workflow & Verified Results](#6-machine-learning-workflow--verified-results)
7. [Retention Strategy & ROI Simulator](#7-retention-strategy--roi-simulator)
8. [System Architecture](#8-system-architecture)
9. [Technology Stack](#9-technology-stack)
10. [Project Structure](#10-project-structure)
11. [Local Setup](#11-local-setup)
12. [Testing](#12-testing)
13. [Cloud Deployment (Render & Vercel)](#13-cloud-deployment-render--vercel)
14. [Future Roadmap](#14-future-roadmap)
15. [Author & Project Links](#15-author--project-links)

---

## 1. Business Problem & Product Overview

Subscription telecom providers face continuous recurring-revenue erosion when high-ARPU customers churn without early intervention. Relying on raw churn percentages or accuracy-optimized models frequently leads to flawed retention decisions caused by:

- **Class Imbalance Blindness:** With 73.46% retained vs. 26.54% churned customers, a naive model can achieve ~73% accuracy while catching zero churners.
- **Small-Segment Noise:** Acting on high churn percentages in tiny cohorts wastes retention budget.
- **Revenue-Blind Targeting:** Treating all churners equally ignores the \$13.17/month ARPU gap between churned and retained subscribers.
- **Exposure vs. Savings Confusion:** Mistaking total churned monthly billing for guaranteed recoverable profit without accounting for offer costs and incremental uplift.

**ChurnIQ** helps analytics, product, and retention teams answer five core questions end-to-end:

1. **Why are customers leaving the telecom company?** *(Chi-square + Cramér's V & Mann-Whitney U diagnostics)*
2. **Which customer segments have the highest churn rates and volume?** *(Volume-weighted segmentation & Contract × Tenure matrix)*
3. **What customer characteristics are associated with churn?** *(Demographics, account, service, and billing analysis)*
4. **How much monthly revenue is associated with churned customers?** *(Revenue exposure & ARPU breakdown)*
5. **How can the business prioritize customers for retention?** *(Calibrated Random Forest risk scoring + ROI scenario simulator)*

---

## 2. Screenshots

### Executive Churn Overview
![Executive Churn Overview](outputs/screenshots/overview_dashboard.png)

### Customer Segmentation & Statistical Analytics
![Customer Segmentation and Statistical Analytics](outputs/screenshots/customer_analytics.png)

### AI Churn Prediction & Factor Breakdown
![AI Churn Prediction](outputs/screenshots/ai_prediction.png)

### Model Performance & Diagnostics
![Model Performance](outputs/screenshots/model_performance.png)

### Executive Business Insights & Retention Playbook
![Business Insights](outputs/screenshots/business_insights.png)

---

## 3. Real Dataset & Data Provenance

ChurnIQ uses the **IBM Telco Customer Churn Dataset**.

- **Source URL:** [Kaggle — IBM Telco Customer Churn Dataset](https://www.kaggle.com/datasets/blastchar/telco-customer-churn)
- **Local Path:** `data/WA_Fn-UseC_-Telco-Customer-Churn.csv`
- **Sample Size:** **7,043 customers**, **21 original columns** (0 duplicate rows)

### Source & Derived Columns

| Column | Type | Origin | Description |
|---|---|---|---|
| `customerID` | String | Source | Unique subscriber identifier (excluded from ML features) |
| `gender`, `SeniorCitizen`, `Partner`, `Dependents` | Categorical / Binary | Source | Customer demographic attributes |
| `tenure` | Integer | Source | Months with the company (0–72) |
| `PhoneService`, `MultipleLines` | Categorical | Source | Voice service subscriptions |
| `InternetService`, `OnlineSecurity`, `OnlineBackup`, `DeviceProtection`, `TechSupport`, `StreamingTV`, `StreamingMovies` | Categorical | Source | Internet tier (`DSL`, `Fiber optic`, `No`) and add-on services |
| `Contract`, `PaperlessBilling`, `PaymentMethod` | Categorical | Source | Billing and commitment structure |
| `MonthlyCharges`, `TotalCharges` | Float | Source | Current monthly bill and cumulative lifetime billing |
| `Churn` | Binary (`Yes`/`No`) | Source | Historical churn outcome (target variable) |
| `ChurnFlag` | Binary (`1`/`0`) | Derived | Numeric churn indicator for analytics |
| `TenureGroup` | Categorical | Derived | `New (0-12m)`, `Medium-Term (13-36m)`, `Long-Term (37-72m)` |
| `MonthlyChargeGroup` | Categorical | Derived | `Low (<$35)`, `Medium ($35-$70)`, `High ($70-$95)`, `Premium (>$95)` |
| `AvgMonthlyCharge` | Float | Derived | `TotalCharges / tenure` (guarded against `tenure == 0`) |

### Data Quality & Limitations
- **`TotalCharges` Coercion:** 11 new customers (`tenure == 0`) have blank `TotalCharges` strings in the raw CSV. These are coerced to `NaN` and median-imputed inside the scikit-learn `Pipeline` during fit/predict without data leakage.
- **Observational Snapshot:** The dataset is a static historical snapshot without timestamps, outage logs, or competitor pricing; statistical findings reflect association rather than causation.

---

## 4. Actual Business & Revenue Results

All metrics below are computed directly from the 7,043 Telco subscriber records by `src/business_analysis.py` and the FastAPI analytics service:

| Metric | Computed Result | Share / Comparison |
|---|---:|---|
| **Total Customer Base** | 7,043 | 100.00% |
| **Retained Customers** | 5,174 | 73.46% |
| **Churned Customers** | 1,869 | 26.54% |
| **Total Monthly Recurring Revenue** | \$456,116.60 | 100.00% |
| **Monthly Revenue — Retained Customers** | \$316,985.75 | 69.50% |
| **Monthly Revenue Associated with Churned Customers** | \$139,130.85 | 30.50% (Revenue Exposure) |
| **Overall ARPU** | \$64.76 / mo | — |
| **Churned vs. Retained ARPU** | \$74.44 vs. \$61.27 | +\$13.17 / mo among churned accounts |

### High-Impact Customer Segments

| Dimension | Segment | Customers | Churned | Churn Rate | Churned Monthly Rev | Share of Churned Rev |
|---|---|---:|---:|---:|---:|---:|
| **Contract × Tenure** | Month-to-month × New (0–12m) | 1,994 (28.3%) | 1,024 | 51.35% | \$68,301.45 | 49.09% |
| **Contract Type** | Month-to-month | 3,875 (55.0%) | 1,655 | 42.71% | \$120,847.10 | 86.86% |
| **Internet Service** | Fiber optic | 3,096 (44.0%) | 1,297 | 41.89% | \$114,300.05 | 82.15% |
| **Payment Method** | Electronic check | 2,365 (33.6%) | 1,071 | 45.29% | \$84,288.75 | 60.58% |
| **Support Add-on** | No Tech Support (w/ Internet) | 3,473 (49.3%) | 1,446 | 41.64% | \$110,709.80 | 79.57% |
| **Security Add-on** | No Online Security (w/ Internet) | 3,498 (49.7%) | 1,461 | 41.77% | \$112,762.75 | 81.05% |

> **Methodological Distinction:** **\$139,130.85/month** measures historical **revenue exposure**, not guaranteed financial loss or recoverable profit. Realistically recoverable revenue depends on retention offer costs and incremental lift validated via controlled A/B testing.

---

## 5. Statistical & Segmentation Methodology

- **Categorical Independence (`scipy.stats.chi2_contingency`):** Evaluates Chi-square significance and **Cramér's V** effect size across all categorical features. Top associations: `Contract` ($V = 0.4101$), `OnlineSecurity` ($V = 0.3474$), `TechSupport` ($V = 0.3429$), `InternetService` ($V = 0.3225$), `PaymentMethod` ($V = 0.3034$). `gender` ($p = 0.487$) and `PhoneService` ($p = 0.339$) are not statistically significant.
- **Numerical Comparisons (`scipy.stats.mannwhitneyu`):** Compares `tenure` (median 10 vs. 38 months; $p < 0.001$, Cohen's $d = -0.852$), `MonthlyCharges` (median \$79.65 vs. \$64.43; $p < 0.001$, $d = 0.446$), and `TotalCharges` ($p < 0.001$, $d = -0.461$).
- **Volume-Tier Guardrail:** Segments representing `< 5%` of the customer base are explicitly flagged so recommendations are never driven by small-sample percentages.

---

## 6. Machine Learning Workflow & Verified Results

The notebook ([notebooks/Telco_Customer_Churn.ipynb](notebooks/Telco_Customer_Churn.ipynb)) implements a leakage-safe `ColumnTransformer` + `Pipeline` across a stratified 80/20 split (`5,634` train / `1,409` test), 5-fold `StratifiedKFold` CV, `class_weight="balanced"` and `SMOTE` imbalance handling, `GridSearchCV` tuning, probability calibration, permutation importance, and `joblib` persistence (`models/telco_churn_pipeline.joblib`).

### Verified Model Comparison (Held-Out Test Set, `n = 1,409`)

| Model | CV Mean F1 | Accuracy | Precision | Recall | F1-Score | ROC-AUC | Log Loss |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Tuned Random Forest (Selected)** | **0.6339** | 0.7566 | 0.5288 | 0.7620 | **0.6243** | 0.8388 | 0.4776 |
| Tuned Logistic Regression | 0.6295 | 0.7424 | 0.5095 | **0.7861** | 0.6183 | 0.8409 | 0.4975 |
| SMOTE Logistic Regression | — | 0.7374 | 0.5034 | 0.7941 | 0.6162 | 0.8400 | 0.4940 |
| Balanced Logistic Regression | — | 0.7381 | 0.5043 | 0.7834 | 0.6136 | 0.8413 | 0.4969 |
| Baseline Logistic Regression | — | 0.8055 | 0.6572 | 0.5588 | 0.6040 | 0.8419 | 0.4205 |
| Tuned Gradient Boosting | 0.5902 | **0.8062** | **0.6735** | 0.5241 | 0.5895 | **0.8434** | **0.4178** |

**Selection Rationale:** In churn retention, missed churners (False Negatives) carry higher recurring-revenue risk than low-cost outreach to a False Positive. Tuned Random Forest delivers the highest CV F1 (**0.6339**) and test F1 (**0.6243**) with **76.20% recall** and well-calibrated probabilities suitable for risk ranking.

---

## 7. Retention Strategy & ROI Simulator

1. **First-90-Day Onboarding:** Target `Month-to-month × New (0–12m)` (51.35% churn; 49.09% of churned revenue) with 30/60/90-day check-ins.
2. **Annual Contract Migration:** Offer fee waivers or loyalty credits to stable month-to-month subscribers (`tenure > 6m`).
3. **Fiber-Optic Quality & Pricing Audit:** Investigate reliability vs. price sensitivity among Fiber-optic users (41.89% churn; \$114,300.05/mo exposure).
4. **Support & Security Bundling:** Bundle 3-month `OnlineSecurity` and `TechSupport` trials for unbundled internet customers.
5. **Auto-Pay Migration & Risk-Scored Outreach:** Incentivize electronic-check users (45.29% churn) to switch to auto-pay and prioritize top-decile risk scores.

The **Retention Simulator** computes scenario estimates (`Expected Customers Saved`, `Gross Revenue Retained`, `Net Benefit`, `ROI %`, and `Break-Even Uplift`) and persists scenarios to SQLite. All simulator outputs are explicitly labeled as scenario estimates pending controlled A/B validation.

---

## 8. System Architecture

```mermaid
flowchart LR
    UI["React 18 + TypeScript + Tailwind<br/>(Vercel)"] -->|REST JSON / CSV| API["FastAPI Backend<br/>(Render)"]
    API -->|Loads Once at Startup| ML["Scikit-learn Pipeline<br/>(telco_churn_pipeline.joblib)"]
    API -->|Analytics & Segmentation| SRC["src/ Analytics Modules<br/>(Pandas / SciPy)"]
    API -->|Persists History & Scenarios| DB[("SQLite<br/>SQLAlchemy")]
    SRC --> DATA[("IBM Telco CSV<br/>7,043 Rows")]
```

- **Backend (`backend/`):** Modular FastAPI service loading the fitted Random Forest pipeline and scored dataset once at startup via `lifespan`, with SQLite persistence for predictions and simulations.
- **Frontend (`frontend/`):** Dark `#0A0E1A` sidebar + light `#F8F9FB` enterprise SaaS dashboard built with React 18, TypeScript, Tailwind CSS, React Router, and Recharts.

---

## 9. Technology Stack

| Category | Technologies |
|---|---|
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide React, React Router |
| **Backend** | Python 3.12, FastAPI, Uvicorn, Pydantic v2, SQLAlchemy 2.0 |
| **Database** | SQLite (`prediction_history` & `retention_simulations`) |
| **Statistics & Analytics** | Pandas, NumPy, SciPy (`chi2_contingency`, `mannwhitneyu`), Statsmodels (`variance_inflation_factor`) |
| **Machine Learning** | Scikit-learn (`RandomForestClassifier`, `ColumnTransformer`, `Pipeline`, `GridSearchCV`), imbalanced-learn (`SMOTE`), Joblib |
| **Testing & BI** | Pytest, HTTPX, Power BI CSV Exports ([Guide](reports/power_bi_dashboard_guide.md)) |

---

## 10. Project Structure

```text
Telco Customer Churn/
├── backend/
│   ├── api/routers/          # health, dashboard, analytics, customers, predictions, models, retention
│   ├── core/config.py        # Env-based settings (model path, data path, CORS, DB)
│   ├── database/             # SQLAlchemy engine & ORM models
│   ├── schemas/churn.py      # Pydantic request/response schemas
│   ├── services/             # prediction_service, analytics_service, retention_service
│   ├── tests/test_api.py     # Pytest integration & formula test suite
│   └── main.py               # FastAPI entry point with lifespan startup
├── frontend/
│   ├── src/
│   │   ├── components/       # Reusable UI primitives (KpiCard, VerdictPanel, ChartHeader, Toast)
│   │   ├── layouts/          # AppLayout (dark sidebar + light workspace)
│   │   ├── pages/            # 8 interactive pages
│   │   ├── services/api.ts   # Typed fetch client
│   │   └── types/churn.ts    # TypeScript interfaces
│   ├── vercel.json           # SPA rewrite config
│   └── package.json
├── data/
│   └── WA_Fn-UseC_-Telco-Customer-Churn.csv
├── models/
│   └── telco_churn_pipeline.joblib
├── notebooks/
│   └── Telco_Customer_Churn.ipynb
├── src/
│   ├── data_cleaning.py
│   ├── eda.py
│   ├── segmentation.py
│   └── business_analysis.py
├── outputs/
│   ├── charts/               # Static analytical PNGs
│   ├── dashboard_data/       # 6 Power BI-ready CSV exports
│   └── screenshots/          # Live ChurnIQ UI screenshots
├── reports/
│   ├── business_insights.md
│   └── power_bi_dashboard_guide.md
├── render.yaml
├── requirements.txt
└── README.md
```

---

## 11. Local Setup

### Prerequisites
- Python 3.12+, Node.js 20+, Git

### Development Mode
```bash
git clone https://github.com/Harshad2321/telco-customer-churn-prediction.git
cd telco-customer-churn-prediction

# Terminal 1 — FastAPI Backend
pip install -r requirements.txt
uvicorn backend.main:app --reload --port 8000

# Terminal 2 — React Frontend
cd frontend
npm install
npm run dev
```

- **Frontend:** `http://localhost:5173`
- **Backend API:** `http://127.0.0.1:8000`

---

## 12. Testing

```bash
# Backend pytest suite (9 passed)
pytest backend/tests/test_api.py -v

# Frontend TypeScript check & production build
cd frontend
npm run build
```

---

## 13. Cloud Deployment (Render & Vercel)

### Backend (Render)
1. Push the repository to GitHub (ensure `models/telco_churn_pipeline.joblib` and `data/WA_Fn-UseC_-Telco-Customer-Churn.csv` are present).
2. Create a **Web Service** on Render using [render.yaml](render.yaml):
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path:** `/api/health`
   - **Environment Variable:** `CHURNIQ_CORS_ORIGINS=https://your-vercel-app.vercel.app`

### Frontend (Vercel)
1. Import the repository in Vercel with **Root Directory** set to `frontend`.
2. Vercel auto-detects Vite (`npm run build`, output `dist`, SPA routing via [frontend/vercel.json](frontend/vercel.json)).
3. Set `VITE_API_URL` to your Render backend URL.

---

## 14. Future Roadmap

- **Completed:** Leakage-safe Random Forest pipeline, statistical & segmentation modules, FastAPI backend with SQLite persistence, vectorized batch CSV scoring, light enterprise React dashboard, ROI retention simulator, Power BI CSV exports, and Render/Vercel configs.
- **Standalone Metaflow Integration:** An independent, Dockerized Metaflow training pipeline (`metaflow_pipeline/`) demonstrating stratified 5-fold CV selection, parallel `foreach`, `@retry`/`resume` recovery, run-ID-scoped artifacts, and Client API inspection is documented in [metaflow_pipeline/README.md](metaflow_pipeline/README.md). *(Personal learning project using Metaflow — not an official upstream Metaflow contribution.)*
- **Planned:** Per-customer SHAP TreeExplainer waterfall plots, cost-sensitive decision-threshold optimization, and automated data/model drift monitoring.

---

## 15. Author & Project Links

**Harshad Agrawal**  
B.Tech — Artificial Intelligence & Machine Learning  
Symbiosis Institute of Technology, Pune

- **GitHub:** [https://github.com/Harshad2321](https://github.com/Harshad2321)
- **LinkedIn:** [https://www.linkedin.com/in/harshad-agrawal-486964322/](https://www.linkedin.com/in/harshad-agrawal-486964322/)
- **Portfolio:** [https://myself-gules-psi.vercel.app/](https://myself-gules-psi.vercel.app/)
