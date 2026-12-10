# REST API Documentation — AI-Driven Business Intelligence Dashboard

Interactive OpenAPI / Swagger UI is available when the Django server is running:
- **OpenAPI Schema:** `GET /api/schema/`
- **Swagger UI:** `GET /api/docs/`

## Authentication & Profile
- `POST /api/auth/register/` — Register Data Analyst or Business Manager account (returns JWT tokens).
- `POST /api/auth/login/` — Authenticate and obtain `access` & `refresh` JWT tokens.
- `POST /api/auth/logout/` — Blacklist `refresh` token.
- `POST /api/auth/token/refresh/` — Refresh access token.
- `GET / PATCH /api/auth/profile/` — Retrieve or update current user profile.
- `POST /api/auth/change-password/` — Update password.
- `GET /api/auth/roles/` — List available roles.
- `GET / PATCH / DELETE /api/admin/users/` — **Admin only:** manage users and role assignments.

## Data Sources & Datasets
- `GET / POST /api/data-sources/` — List or register data sources (Admin/Analyst).
- `GET / PATCH / DELETE /api/data-sources/{id}/` — Manage owned data source.
- `POST /api/data-sources/{id}/check-connection/` — Validate source metadata and update status.
- `POST /api/datasets/upload/` — Upload CSV or Excel dataset (`multipart/form-data`, max 25 MB).
- `GET /api/datasets/` — List authorized datasets.
- `GET / DELETE /api/datasets/{id}/` — Retrieve details or delete dataset.
- `GET /api/datasets/{id}/preview/?limit=50&offset=0` — Preview dataset rows.
- `GET /api/datasets/{id}/status/` — View processing status and latest ETL run.

## Dashboards & Business Analytics
- `GET / POST / PATCH / DELETE /api/dashboards/` — Manage BI dashboards.
- `GET / POST / PATCH / DELETE /api/dashboard-widgets/` — Manage dashboard widgets.
- `GET /api/analytics/datasets/{id}/kpis/` — Compute KPIs (supports `start_date`, `end_date`, `category`, `product`). Unavailable columns are never fabricated.
- `GET /api/analytics/datasets/{id}/performance/` — Product, category, and monthly breakdowns.
- `GET /api/analytics/datasets/{id}/trends/` — Historical trend direction and growth rate.
- `GET /api/analytics/datasets/{id}/anomalies/` — Executed anomaly detection results.
- `GET /api/analytics/datasets/{id}/predictions/` — Executed ML forecast results (distinct from actuals).
- `GET / PATCH /api/recommendations/` — View and update AI business recommendations.

## Reporting, Alerts & Audit Logs
- `POST /api/reports/generate/` — Generate JSON or CSV KPI report (Admin/Business Manager).
- `GET /api/reports/` & `GET /api/reports/{id}/download/` — List and download reports.
- `GET /api/alerts/`, `POST /api/alerts/{id}/mark-read/`, `POST /api/alerts/mark-all-read/`, `GET /api/alerts/unread-count/` — Manage notifications.
- `GET /api/audit-logs/` — **Admin only:** retrieve filterable audit logs (`?action=...&entity=...`).
