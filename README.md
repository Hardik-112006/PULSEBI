# AI-Driven Business Intelligence Dashboard

An intelligent, full-stack Business Intelligence platform that transforms raw business data into interactive visualizations, KPI analytics, ML predictions, anomaly detection, actionable recommendations, and natural-language insights.

## Project Structure

```text
AI BUSINESS INTELLIGENCE DASHBOARD/
├── frontend/          # React + TypeScript + Tailwind CSS + Plotly.js + Axios + React Router
├── backend/           # Django + Django REST Framework + PostgreSQL / SQLite dev fallback
├── database/          # Database schema documentation, SQL scripts, and ERD references
├── ml_engine/         # Data cleaning, ETL pipelines, forecasting, anomaly detection & AI modules
├── datasets/          # Local dataset storage (raw/ and processed/ kept strictly separate)
├── documentation/     # System architecture, API specs, and setup guides
├── .env.example       # Environment variable template
└── README.md          # Project overview, setup, and phased progress tracker
```

## Technology Stack

- **Frontend:** React, TypeScript, Tailwind CSS, Plotly.js, Axios, React Router, Vitest, React Testing Library
- **Backend:** Python, Django, Django REST Framework, django-cors-headers, Pytest
- **Database:** PostgreSQL (Django ORM; SQLite supported for local dev/testing)
- **Data & AI/ML:** Pandas, NumPy, Scikit-learn, LLM API integration (planned in later phases)
- **Deployment:** Docker, Render / AWS (planned in later phases)

## Development Progress Checklist

- [x] **Phase 1:** Project Foundation (Folder structure, React & Django setup, health-check API, env & docs)
- [x] **Phase 2:** Database Architecture & Core Relational Models (12 normalized entities, migrations, indexes, admin & seed data)
- [x] **Phase 3:** Django Backend & REST APIs (JWT auth, RBAC, Data Sources, Datasets, Dashboards, KPIs, Analytics, Reports, Alerts, Audit Logs & OpenAPI docs)
- [x] **Phase 4 (ETL Engine):** Data Ingestion & ETL Pipeline (`EXTRACT -> TRANSFORM -> VALIDATE -> LOAD`, CSV/Excel connectors, schema mapping, async ETL runs)
- [x] **Phase 5 (Frontend & BI Dashboard):** React + Tailwind + Plotly.js + Axios SaaS UI (Auth, KPI Dashboard, Analytics Filters, Data/ETL Management, AI Insights, Forecasting, Chat UI, Reports, Alerts, Settings)
- [x] **Phase 6 (AI & ML Engine):** Scikit-learn Forecasting (MAE/RMSE/R²), Isolation Forest Anomaly Detection, Trend & Root Cause Analysis, Recommendations & Grounded AI Assistant
- [ ] **Phase 3:** Data Ingestion, Automated ETL & Dataset Management
- [ ] **Phase 4:** KPI Engine & Interactive BI Dashboard
- [ ] **Phase 5:** AI/ML Analytics (Forecasting, Anomaly Detection, Trend & Root Cause)
- [ ] **Phase 6:** AI Chat Assistant, Recommendations, Reports & Smart Alerts
- [ ] **Phase 7:** Hardening, Comprehensive Testing & Deployment

## Quick Start

See [documentation/setup.md](documentation/setup.md) for full setup instructions and [documentation/architecture.md](documentation/architecture.md) for the technical architecture.
