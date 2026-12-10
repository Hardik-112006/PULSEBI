# Database Architecture & Schema Documentation

## 1. Overview

The persistence layer uses **PostgreSQL** via **Django ORM** (with SQLite supported as a local development/test fallback when `DB_ENGINE=sqlite3`). All 12 core domain entities live in the `core` Django app and are normalized to avoid duplication while preserving raw vs. processed dataset lineage.

## 2. Entity-Relationship Diagram

```mermaid
erDiagram
    Role ||--o{ User : "assigned to"
    User ||--o{ AuditLog : "performs"
    User ||--o{ DataSource : "owns"
    User ||--o{ Dataset : "owns"
    DataSource ||--o{ Dataset : "ingests"
    Dataset ||--o{ DataProcessingRun : "processed by"
    User ||--o{ Dashboard : "owns"
    Dashboard ||--o{ DashboardWidget : "contains"
    Dataset ||--o{ DashboardWidget : "powers"
    Dataset ||--o{ AIAnalytics : "analyzed by"
    AIAnalytics ||--o{ AIRecommendation : "generates"
    User ||--o{ Report : "owns"
    Dataset ||--o{ Report : "summarizes"
    User ||--o{ Alert : "receives"
    Dataset ||--o{ Alert : "triggers"
```

## 3. Entities, Constraints, and Deletion Policies

| Entity | Table Name | Key Constraints & Indexes | Deletion Policy Highlights |
| :--- | :--- | :--- | :--- |
| `Role` | `roles` | Unique `code`, `name`; indexed `code` | `PROTECT` when referenced by `User` |
| `User` | `users` | Unique `username`, `email`; index `(role, is_active)` | Custom `AbstractUser` (`AUTH_USER_MODEL`) |
| `AuditLog` | `audit_logs` | Indexes `(user, timestamp)`, `(entity, timestamp)` | `SET_NULL` on `user` to preserve audit trail |
| `DataSource` | `data_sources` | Unique `(owner, name)`; index `(owner, source_type)` | `PROTECT` on `owner` |
| `Dataset` | `datasets` | Unique `(owner, name)`; index `(owner, processing_status)` | `SET_NULL` on `data_source`, `PROTECT` on `owner` |
| `DataProcessingRun` | `data_processing_runs` | Index `(dataset, status)`; `completed_at >= started_at` | `CASCADE` on `dataset`, `SET_NULL` on `triggered_by` |
| `Dashboard` | `dashboards` | Unique `(owner, title)` | `CASCADE` on `owner` |
| `DashboardWidget` | `dashboard_widgets` | Unique `(dashboard, title)`; index `(dashboard, display_order)` | `CASCADE` on `dashboard`, `SET_NULL` on `dataset` |
| `AIAnalytics` | `ai_analytics` | Index `(dataset, analysis_type)` | `CASCADE` on `dataset`, `SET_NULL` on `triggered_by` |
| `AIRecommendation` | `ai_recommendations` | Index `(priority, status)` | `CASCADE` on `analysis` |
| `Report` | `reports` | Index `(owner, report_type)` | `PROTECT` on `owner`, `SET_NULL` on `dataset` |
| `Alert` | `alerts` | Index `(recipient, is_read, created_at)`; `read_at` validation | `CASCADE` on `recipient`, `SET_NULL` on `dataset` |

## 4. PostgreSQL Configuration

Configure PostgreSQL in `.env` (never hardcode passwords in source code):

```env
DB_ENGINE=postgresql
DB_NAME=ai_bi_dashboard
DB_USER=postgres
DB_PASSWORD=your_secure_password
DB_HOST=127.0.0.1
DB_PORT=5432
```

Then run migrations and seed development data:

```powershell
cd backend
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_db
```
