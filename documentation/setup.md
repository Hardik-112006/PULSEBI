# Setup Instructions

## Prerequisites

- **Python:** 3.11+ (verified on Python 3.14.3)
- **Node.js & npm:** Node 20+ (verified on Node v24.4.1, npm 11.6.0)
- **PostgreSQL:** 14+ (optional for Phase 1 local dev; SQLite fallback is enabled by default)
- **Git**

## 1. Environment Configuration

Copy the template `.env.example` to `.env` in the project root (or `backend/.env`):

```powershell
Copy-Item .env.example .env
```

By default, `DB_ENGINE=sqlite3` is configured for immediate local development. To use PostgreSQL, set `DB_ENGINE=postgresql` and provide your `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, and `DB_PORT`.

## 2. Backend Setup (Django)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

The backend API will be available at `http://127.0.0.1:8000/`.
Health check endpoint: `http://127.0.0.1:8000/api/health/`

### Running Backend Tests

```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest
```

## 3. Frontend Setup (React + Vite)

Open a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

The frontend will be available at `http://localhost:5173/`.
Vite is configured to proxy `/api/*` requests to `http://127.0.0.1:8000`.

### Running Frontend Tests

```powershell
cd frontend
npm test
```
