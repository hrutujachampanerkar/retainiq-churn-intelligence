# RetainIQ — Customer Churn & Retention Intelligence Platform

An end-to-end, portfolio-ready **Customer Churn & Retention Intelligence Platform** built with **FastAPI**, **SQLAlchemy** (PostgreSQL / SQLite), **scikit-learn**, **SHAP Explainable AI**, **ReportLab PDF**, and **React + TypeScript + Tailwind + Recharts**.

> Demonstrates the complete analytics & ML lifecycle: raw data ingestion & validation → relational SQL storage → RFM segmentation → leakage-free temporal churn modeling → explainable AI → retention playbooks & financial ROI simulation → executive PDF reporting → Docker Compose deployment.

---

## System Architecture

```mermaid
flowchart LR
    A["CSV / Excel / Parquet / BigQuery"] --> B["Ingestion & Validation Engine"]
    B --> C["PostgreSQL / SQLite (SQLAlchemy + Alembic)"]
    C --> D["RFM Scoring & Segmentation"]
    C --> E["Leakage-Free Feature Engineering"]
    E --> F["ML Trainer (LogReg / RF / GB)"]
    F --> G["Churn Model (.joblib) + SHAP Explainer"]
    D --> H["FastAPI REST API (/api/*)"]
    G --> H
    C --> H
    H --> I["React + Vite + TypeScript Dashboard"]
    H --> J["Executive PDF Report Generator"]
```

---

## Key Capabilities

| Layer | Highlights |
| --- | --- |
| **Data Ingestion & Quality** | Drag-and-drop CSV/Excel/Parquet upload, auto-detected column mapping, date/amount validation, duplicate stripping, ingestion audit logs, real-time SQL null-rate checks, optional BigQuery connector config |
| **Relational Data Model** | Normalized `customers`, `orders`, `rfm_scores`, `churn_labels`, `model_runs`, and `ingestion_logs` tables with SQLAlchemy ORM & Alembic migrations |
| **RFM Segmentation** | Percentile-based 1–5 R/F/M scoring mapped to 10 business cohorts (`Champions`, `Loyal Customers`, `Can't Lose Them`, `At Risk`, `Hibernating`, etc.) + interactive 5×5 heatmap |
| **Leakage-Free ML Pipeline** | Strict temporal cutoff (`observation_date = max_date − 90d`). Features use only historical orders `≤ observation_date`; labels evaluate activity in `(observation_date, observation_date + 90d]`. Compares **Logistic Regression**, **Random Forest**, and **Gradient Boosting** on held-out 80/20 split and selects the winner by **ROC-AUC** |
| **Explainable AI** | Global feature importance chart + per-customer positive/negative churn drivers via SHAP (`TreeExplainer`/`LinearExplainer`) with calibrated baseline-perturbation fallback |
| **Financial Impact Simulator** | Interactive sliders for targeted accounts, response rate, retention rate, CLV, discount %, and campaign cost — computing recovered revenue, net benefit, ROI %, payback ratio, and break-even retention live |
| **Executive PDF & CSV Export** | One-click 1-page executive PDF summary populated strictly with live DB metrics + filtered customer CSV exports |
| **Docker & Testing** | Full `docker-compose.yml` (`db`, `backend`, `frontend`) + pytest unit & API integration tests |

---

## Latest Verified Benchmark (Synthetic Seed Dataset, `seed=42`)

- **Customers:** `6,000`
- **Transactions:** `70,210` across 30 months
- **Best Model Selected (by ROC-AUC):** `RandomForest` (outperforming LogisticRegression & GradientBoosting on held-out 20% test split)
- **Test ROC-AUC:** `0.9505`

---

## Quickstart

### Option 1: Docker Compose (PostgreSQL + Backend + Frontend)

```bash
cp .env.example .env
docker compose up --build
```

- Frontend Dashboard: `http://localhost:5173`
- FastAPI Backend & Swagger Docs: `http://localhost:8000/docs`

### Option 2: Local Development (Zero-setup SQLite fallback)

```bash
# 1. Seed DB (generates data/sample.parquet if missing, computes RFM, trains ML models)
python backend/seed_db.py

# 2. Start FastAPI backend
cd backend
uvicorn app.main:app --reload --port 8000

# 3. Start React frontend (in a second terminal)
cd frontend
npm install
npm run dev
```

---

## Connecting Real Data Sources

1. **CSV / Excel / Parquet Upload:** Open the **Data & Pipeline** tab and drop your file. Required columns (auto-mapped from common aliases like `client_id`, `purchase_date`, `total`) are `customer_id`, `order_date`, and `amount`.
2. **PostgreSQL:** Set `DATABASE_URL=postgresql://user:pass@host:5432/dbname` in `.env` and run `alembic upgrade head` inside `backend/`.
3. **Google BigQuery (Optional):** Configure `BIGQUERY_PROJECT_ID`, `BIGQUERY_DATASET`, `BIGQUERY_TABLE`, and `GOOGLE_APPLICATION_CREDENTIALS` in `.env`.

---

## Project Structure

```text
retainiq/
├── backend/
│   ├── alembic/                # Database migrations
│   ├── app/
│   │   ├── api/v1/endpoints/   # REST endpoints (dashboard, customers, RFM, ML, reports, quality)
│   │   ├── analytics/          # RFM scoring, leakage-free features, dynamic KPIs
│   │   ├── core/               # Pydantic settings
│   │   ├── data_ingestion/     # Schema validator + CSV/Excel/Parquet connectors
│   │   ├── database/           # SQLAlchemy engine & ORM models
│   │   ├── ml/                 # Multi-model trainer, batch predictor, SHAP explainer
│   │   ├── pipeline/           # Orchestration & health monitoring
│   │   ├── quality/            # Data quality profiling
│   │   ├── recommendations/    # Retention playbooks & ROI simulator
│   │   ├── reports/            # Executive PDF generator (ReportLab + PDF 1.4 fallback)
│   │   └── main.py             # FastAPI app entrypoint
│   ├── requirements.txt
│   └── seed_db.py
├── frontend/
│   └── src/
│       ├── charts/             # Recharts visualizations (Trend, Risk, RFM, SHAP, ROC)
│       ├── components/         # KPICard, CustomerTable, Modal, FileUploader, Simulator
│       ├── hooks/              # Data fetching & export hooks
│       ├── pages/              # 6 interactive workspace views
│       └── services/           # Typed API client
├── data/                       # Deterministic sample_generator.py + sample.parquet
├── models/                     # Saved churn_model.joblib
├── reports/                    # Generated executive PDFs
├── tests/                      # pytest unit & integration tests
├── Dockerfile.backend
├── Dockerfile.frontend
└── docker-compose.yml
```

---

## Running Tests

```bash
pytest -v
```

---

## Known Limitations & Roadmap

- Synthetic dataset simulates realistic customer archetypes; connect real production warehouse transactions for live calibration.
- BigQuery connector configuration is wired and ready; service-account query execution can be enabled via `google-cloud-bigquery`.
- Planned upgrades: cohort retention curves, survival analysis (Kaplan-Meier / Cox PH), multi-tenant auth, and A/B uplift modeling.
