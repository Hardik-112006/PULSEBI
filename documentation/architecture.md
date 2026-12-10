# System Architecture — AI-Driven Business Intelligence Dashboard

## 1. Architectural Overview

The platform follows a modular, layered architecture with strict separation of concerns across five domains:

1. **Presentation Layer (`frontend/`)** — React + TypeScript + Tailwind CSS + Plotly.js + Axios + React Router. Responsible solely for UI rendering, interactive charts, routing, and communicating with the backend via REST APIs.
2. **API & Application Layer (`backend/`)** — Django + Django REST Framework. Handles authentication, role-based access control (RBAC), request validation, orchestration, and REST endpoints.
3. **Data & ML Engine (`ml_engine/`)** — Isolated Python modules using Pandas, NumPy, and Scikit-learn for ETL, data cleaning, KPI computation, forecasting, anomaly detection, trend/root-cause analysis, and AI-assisted insights.
4. **Persistence Layer (`database/` & PostgreSQL)** — Normalized relational database managed through Django ORM, with SQLite supported as a lightweight local development/testing fallback.
5. **Dataset Storage (`datasets/`)** — Strict separation between immutable original uploads (`datasets/raw/`) and cleaned/transformed datasets (`datasets/processed/`).

## 2. High-Level Data Flow

```text
Data Sources (CSV / Excel / REST API / DB)
  │
  ▼
Data Ingestion & Raw Storage (datasets/raw/)
  │
  ▼
Automated ETL & Data Cleaning (ml_engine/)
  │
  ▼
Processed Dataset Storage (datasets/processed/ + PostgreSQL)
  │
  ▼
KPI Engine & AI/ML Analytics (Forecasting, Anomalies, Trends, Root Cause)
  │
  ▼
Django REST API (RBAC-enforced endpoints)
  │
  ▼
React + Plotly.js Dashboard, Reports, Smart Alerts & AI Chat Assistant
```

## 3. Planned Core Modules (Phased Rollout)

- **Phase 1 (Current):** Project structure, React & Django initialization, environment config, health-check API, frontend-backend integration.
- **Phase 2:** Normalized relational schema (`User`, `Role`, `DataSource`, `Dataset`, `DataProcessingRun`, `Dashboard`, `DashboardWidget`, `AIAnalytics`, `AIRecommendation`, `Report`, `Alert`, `AuditLog`) + JWT/session auth + backend RBAC (`Admin`, `Business Manager`, `Data Analyst`).
- **Phase 3:** CSV/Excel/API/DB ingestion, automated ETL & cleaning pipeline, raw vs. processed dataset management.
- **Phase 4:** KPI calculation engine (no fabricated fields) & interactive Plotly.js BI dashboard with filters.
- **Phase 5:** ML forecasting (Sales, Revenue), anomaly detection, trend & root cause analysis with leak-free train/test evaluation.
- **Phase 6:** Grounded AI Chat Assistant, AI recommendations, automated report generation, smart alerts, and audit logging.
- **Phase 7:** Full test suite hardening, Dockerization, and deployment configuration.

## 4. Phase 1 API Contract

- `GET /api/health/`
  - Returns service status (`ok` or `degraded`), application name, version, UTC timestamp, and database connectivity status.
