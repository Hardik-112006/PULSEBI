# AI-Driven Business Intelligence Dashboard (PulseBI)

An enterprise-grade, full-stack Business Intelligence platform that transforms raw business datasets into interactive visualizations, KPI analytics, validated ML forecasts, anomaly detections, root cause attribution, actionable recommendations, automated reports, and grounded natural-language insights.

---

## 1. Problem Statement

Traditional BI dashboards report *what happened* using static charts, leaving decision-makers to manually clean messy spreadsheets, diagnose why performance shifted, and guess future demand. Small and mid-sized organizations lack an integrated, role-secured platform that unifies ETL data preparation, KPI monitoring, predictive ML, and natural-language Q&A without fabricating metrics.

## 2. Objectives

- Automate **CSV and Excel** data ingestion, cleaning, schema mapping, and validation while preserving raw uploads separately from processed datasets.
- Enforce **backend Role-Based Access Control (RBAC)** for **Admin**, **Business Manager**, and **Data Analyst** roles.
- Compute real-time business KPIs strictly from available dataset columns without fabricating missing fields.
- Train and evaluate time-series forecasting models chronologically (**MAE**, **RMSE**, **R²**), detect anomalies (**Isolation Forest**), and attribute period-over-period root cause contributors.
- Provide a grounded **AI Assistant** and automated **CSV/JSON Reporting** with **Smart Alerts** and **Audit Logging**.

## 3. Key Features

- **Authentication & RBAC:** JWT login/register/logout (token blacklisting), profile & password management, and backend-enforced role permissions.
- **Data Ingestion & ETL:** `EXTRACT → TRANSFORM → VALIDATE → LOAD` pipeline with asynchronous execution, duplicate removal, date/currency normalization, IQR outlier detection, and run history.
- **Interactive BI Dashboard & Analytics:** KPI cards, date/category/product filters, and Plotly.js charts with light/dark theme support.
- **AI & ML Engine:** Sales & Revenue Forecasting (`MovingAverageBaseline`, `RidgeRegression`, `RandomForestRegressor`), Anomaly Detection, Trend & Root Cause Analysis, Evidence-Backed Recommendations, and Grounded AI Chat Assistant.
- **Reporting, Alerts & Audit:** Downloadable CSV/JSON KPI reports, unread notification badges, and Admin-only audit logs.

## 4. Technology Stack

- **Frontend:** React 19, TypeScript, Tailwind CSS v4, Plotly.js, Axios, React Router, Lucide Icons, Vitest, React Testing Library
- **Backend:** Python 3.14, Django 6.1, Django REST Framework, SimpleJWT, drf-spectacular (OpenAPI/Swagger), Gunicorn, WhiteNoise
- **Database:** PostgreSQL (Django ORM; SQLite supported for local dev/test)
- **Data & ML:** Pandas, NumPy, Scikit-learn, OpenPyXL
- **Deployment:** Docker, Docker Compose, Nginx, Render Blueprint (`render.yaml`)

## 5. System Architecture

```text
Data Sources (CSV / Excel / REST API / DB)
  │
  ▼
Data Ingestion & Raw Storage (datasets/raw/)
  │
  ▼
Automated ETL & Cleaning (ml_engine/etl/)
  │
  ▼
Processed Storage (datasets/processed/) + PostgreSQL
  │
  ▼
KPI Engine & ML Models (ml_engine/models/)
  │
  ▼
Django REST API (RBAC + JWT + OpenAPI)
  │
  ▼
React + Tailwind + Plotly.js Dashboard
```

Detailed architecture notes: [documentation/architecture.md](documentation/architecture.md).

## 6. Database Design

12 normalized relational entities managed via Django ORM:
`Role`, `User`, `AuditLog`, `DataSource`, `Dataset`, `DataProcessingRun`, `Dashboard`, `DashboardWidget`, `AIAnalytics`, `AIRecommendation`, `Report`, and `Alert`.

Full ERD, indexes, constraints, and deletion policies: [database/schema.md](database/schema.md).

## 7. API Documentation

Interactive OpenAPI / Swagger UI is served at:
- `GET /api/schema/`
- `GET /api/docs/`

Full endpoint reference: [documentation/api.md](documentation/api.md).

## 8. ML & ETL Workflow

- **ETL Pipeline:** [documentation/etl.md](documentation/etl.md)
- **ML Engine & Limitations:** [documentation/ml_engine.md](documentation/ml_engine.md)

Workflow: `Raw Data → Cleaning → Feature Engineering → Chronological Train/Test Split → Model Training → Evaluation (MAE/RMSE/R²) → Model Selection → Prediction → Dashboard`.

## 9. Installation & Environment Setup

Copy `.env.example` to `.env` and configure your environment variables (never commit `.env` or real secrets).

### Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_db
python manage.py runserver
```

### Frontend
```powershell
cd frontend
npm install
npm run dev
```

Full setup guide: [documentation/setup.md](documentation/setup.md).

## 10. Deployment Guide

Production Dockerfiles (`backend/Dockerfile`, `frontend/Dockerfile`), `docker-compose.yml`, and `render.yaml` are configured with Gunicorn, WhiteNoise static files, Nginx SPA/API proxying, and PostgreSQL.

Full deployment instructions: [documentation/deployment.md](documentation/deployment.md).

## 11. UI Overview & Screenshots

> **Note:** Capture live screenshots from `http://localhost:5173` during project evaluation for your academic report (`Dashboard`, `Analytics`, `Data Management`, `Forecasting`, `AI Assistant`).

## 12. Testing Results (Verified Locally)

- **`ml_engine` ETL & ML Suite (`pytest ml_engine/tests`):** **16 passed** in 16.36s (extraction, cleaning, validation, pipeline, forecasting, anomaly detection, trends, root cause, recommendations, assistant, and chronological split validation).
- **`backend` API, DB, Security & E2E Suite (`pytest`):** **16 passed** in 89.90s (health check, models & constraints, JWT auth, RBAC, data sources & datasets, ETL API, KPI & analytics APIs, ML APIs, reports/alerts/audit, security isolation, and full E2E workflow).
- **`frontend` Unit & Integration Suite (`npm test`):** **4 passed** (auth redirect, live KPI dashboard + theme toggle, RBAC route restriction, AI Assistant interaction).
- **`frontend` Production Build (`npm run build`):** `tsc -b && vite build` succeeded in 8.44s.

## 13. Development Progress Checklist

- [x] **Phase 1:** Project Foundation
- [x] **Phase 2:** Database Architecture & Core Relational Models
- [x] **Phase 3:** Django Backend & REST APIs
- [x] **Phase 4:** Data Ingestion & ETL Engine
- [x] **Phase 5:** React Frontend & BI Dashboard
- [x] **Phase 6:** AI & Machine Learning Engine
- [x] **Phase 7:** Comprehensive Testing, Deployment Config & Final Documentation

## 14. Known Limitations & Future Enhancements

- **Live External Connectors:** `RestAPIConnector` and `DatabaseConnector` define extensible interfaces; live external SQL/API sync requires connector-specific credentials and drivers.
- **Email Password Reset:** Self-service email token reset (`POST /api/auth/password-reset/`) requires an SMTP provider configuration.
- **Forecasting Horizon:** Requires at least 6 continuous dated periods; cannot anticipate unrecorded external events.
- **Future Enhancements:** Celery/Redis distributed task queue for multi-gigabyte datasets, scheduled recurring PDF/email reports, and live PostgreSQL/cloud warehouse connectors.
