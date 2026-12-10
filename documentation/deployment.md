# Production Deployment Guide

## 1. Docker Compose Deployment

1. Copy `.env.example` to `.env` and set strong values for `DJANGO_SECRET_KEY`, `DB_PASSWORD`, `DJANGO_ALLOWED_HOSTS`, and `CORS_ALLOWED_ORIGINS` (`DJANGO_DEBUG=False`).
2. Build and launch PostgreSQL, Django (Gunicorn + WhiteNoise), and React (Nginx):

```bash
docker compose up --build -d
```

3. Seed initial roles and demo users (optional):

```bash
docker compose exec backend python manage.py seed_db
```

The frontend will be served on `http://localhost:3000` and the backend API on `http://localhost:8000`.

## 2. Render Blueprint Deployment

A ready-to-use `render.yaml` is included in the repository root for deploying:
- `ai-bi-postgres` (Managed PostgreSQL)
- `ai-bi-backend` (Python + Gunicorn + WhiteNoise static files + automatic migrations)
- `ai-bi-frontend` (Static Vite production build)

Set `CORS_ALLOWED_ORIGINS` and `VITE_API_BASE_URL` to match your Render service URLs, and optionally configure `LLM_API_KEY` in the Render dashboard.
