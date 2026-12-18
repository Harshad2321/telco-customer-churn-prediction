# ChurnIQ — Telecom Customer Intelligence & Retention Platform

A full-stack **Data Analytics, Business Intelligence, and AI/ML SaaS Platform** built on the IBM Telco Customer Churn dataset (7,043 subscribers). ChurnIQ combines interactive executive KPIs, statistical churn diagnostics, calibrated Random Forest risk scoring, batch CSV predictions, and scenario-based retention ROI simulation.

> **Live Demo:** `https://your-churniq-app.vercel.app` *(Deploy frontend on Vercel + backend on Render using the instructions below)*

![Python](https://img.shields.io/badge/Python-3.12-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688)
![React](https://img.shields.io/badge/React-18%20%2B%20TypeScript-61dafb)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.9-orange)
![License](https://img.shields.io/badge/License-MIT-green)

---

## Key Features

- **Overview Dashboard:** Dynamic KPI cards (Total Customers, Churned Customers, Churn Rate, MRR, Revenue at Risk, Avg Tenure) with 6 interactive filters and Recharts visualizations.
- **Customer Analytics:** Volume-weighted segmentation, Contract × Tenure priority matrix, Chi-square + Cramér's V effect sizes, Mann-Whitney U tests, and downloadable CSV reports.
- **AI Churn Prediction:** Single-customer risk scoring (0–100%), Low/Medium/High risk tiers, calibrated confidence notes, factor attributions, and SQLite prediction history.
- **Batch CSV Prediction:** Drag-and-drop CSV upload, schema validation, vectorized scoring, high-risk filtering, and downloadable scored CSV exports.
- **Customer Explorer:** Searchable, sortable, paginated table of all 7,043 subscribers with a detail drawer keeping **Historical Churn** strictly separate from **Predicted Risk Score**.
- **Retention Strategy Simulator:** Interactive ROI, net benefit, and break-even uplift calculator with SQLite scenario persistence.
- **Model Performance:** Verified model comparison table, confusion matrix, ROC curve, Precision-Recall curve, and feature importance diagnostics.
- **Business Insights:** Dynamically computed revenue exposure and actionable retention playbook.

---

## System Architecture

```mermaid
flowchart LR
    UI["React + TypeScript + Tailwind<br/>(Vercel)"] -->|REST JSON / CSV| API["FastAPI Backend<br/>(Render)"]
    API -->|Loads Once at Startup| ML["Scikit-learn Pipeline<br/>(telco_churn_pipeline.joblib)"]
    API -->|Analytics & Segmentation| SRC["src/ Analytics Modules<br/>(Pandas / SciPy)"]
    API -->|Persists History & Scenarios| DB[("SQLite<br/>SQLAlchemy")]
    SRC --> DATA[("IBM Telco CSV<br/>7,043 Rows")]
```

---

## Tech Stack

| Layer | Technologies |
|---|---|
| **Frontend** | React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide React, React Router |
| **Backend** | Python 3.12, FastAPI, Pydantic v2, Uvicorn, SQLAlchemy (SQLite) |
| **Data & ML** | Pandas, NumPy, SciPy, Statsmodels, scikit-learn, imbalanced-learn, Joblib |
| **Testing & BI** | Pytest, FastAPI TestClient, Power BI CSV Exports ([Guide](reports/power_bi_dashboard_guide.md)) |

---

## Verified Business & ML Results

### Business Findings (Computed from Dataset)
- **Customer Base:** 7,043 customers | **1,869 churned (26.54%)** | 5,174 retained (73.46%).
- **Monthly Recurring Revenue:** **\$456,116.60/month** total | **\$139,130.85/month** (30.50%) associated with churned customers.
- **Highest-Priority Segment:** `Month-to-month × New (0–12m)` — 1,994 customers (28.31% of base), **51.35% churn rate**, **\$68,301.45/month** churned revenue (49.09% of all churned revenue).

### Verified Model Comparison (Held-Out Test Set, `n = 1,409`)

| Model | CV Mean F1 | Accuracy | Precision | Recall | F1-Score | ROC-AUC |
|---|---:|---:|---:|---:|---:|---:|
| **Tuned Random Forest (Selected)** | **0.6339** | 0.7566 | 0.5288 | 0.7620 | **0.6243** | 0.8388 |
| Tuned Logistic Regression | 0.6295 | 0.7424 | 0.5095 | **0.7861** | 0.6183 | 0.8409 |
| Baseline Logistic Regression | — | 0.8055 | 0.6572 | 0.5588 | 0.6040 | 0.8419 |
| Tuned Gradient Boosting | 0.5902 | **0.8062** | **0.6735** | 0.5241 | 0.5895 | **0.8434** |

---

## API Documentation

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Health check & ML model readiness |
| `GET` | `/api/dashboard/overview` | Filtered KPIs and dashboard chart series |
| `GET` | `/api/analytics/churn` | Chi-square, Mann-Whitney U, and dynamic insights |
| `GET` | `/api/analytics/segments` | Ranked segments and Contract × Tenure matrix |
| `GET` | `/api/analytics/revenue` | Monthly revenue exposure breakdown |
| `GET` | `/api/customers` | Searchable, paginated customer explorer |
| `GET` | `/api/customers/{customer_id}` | Customer profile detail |
| `POST` | `/api/predict` | Single-customer churn prediction + explainability |
| `POST` | `/api/predict/batch` | Batch CSV upload & scoring |
| `GET` | `/api/predictions/history` | Saved prediction history (SQLite) |
| `GET` | `/api/models/performance` | Verified model metrics, CM, ROC/PR curves |
| `POST` | `/api/retention/simulate` | Retention campaign ROI & break-even simulator |

Interactive OpenAPI docs are available locally at `http://127.0.0.1:8000/docs`.

---

## Local Development

### 1. Backend Setup
```bash
git clone https://github.com/Harshad2321/telco-customer-churn-prediction.git
cd telco-customer-churn-prediction
pip install -r requirements.txt
uvicorn backend.main:app --reload --port 8000
```

### 2. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser. Vite proxies `/api/*` requests to `http://127.0.0.1:8000`.

### 3. Run Tests & Production Build
```bash
pytest backend/tests/test_api.py -v
cd frontend && npm run build
```

---

## Deployment Instructions

### Backend (Render)
1. Push the repository to GitHub (ensure `models/telco_churn_pipeline.joblib` and `data/WA_Fn-UseC_-Telco-Customer-Churn.csv` are present).
2. Create a new **Web Service** on Render using [render.yaml](render.yaml):
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path:** `/api/health`
   - **Environment Variable:** `CHURNIQ_CORS_ORIGINS=https://your-vercel-app.vercel.app`

### Frontend (Vercel)
1. Import the repository in Vercel with **Root Directory** set to `frontend`.
2. Vercel detects Vite automatically (`npm run build`, output `dist`, SPA routing via [frontend/vercel.json](frontend/vercel.json)).
3. Set `VITE_API_URL` to your Render backend URL (e.g. `https://churniq-api.onrender.com`).

---

## Screenshots

> Add screenshots of the Overview Dashboard, AI Prediction, and Retention Simulator pages after running locally or deploying.

---

## Future Improvements
- Per-customer SHAP TreeExplainer waterfall plots.
- Cost-sensitive threshold optimization aligned with retention offer budgets.
- Automated data/model drift monitoring.
