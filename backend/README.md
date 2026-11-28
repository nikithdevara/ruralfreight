# RuralFreight Backend (Phase 1 — Foundation)

FastAPI + SQLAlchemy 2.x + PostgreSQL/PostGIS + Alembic foundation for the RuralFreight Collaborative Freight Intelligence & Optimization Platform.

## Baseline Stack
- **Python:** 3.12+ (Docker baseline `python:3.12-slim`)
- **Web:** FastAPI + Pydantic v2 + Uvicorn
- **Database:** PostgreSQL 16 + PostGIS 3.4 (`postgis/postgis:16-3.4`)
- **ORM & Migrations:** SQLAlchemy 2.x + GeoAlchemy2 + Alembic
- **Quality:** Pytest, Ruff, MyPy

## Local Setup

### 1. Python Environment
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

### 2. PostgreSQL + PostGIS (Docker — Recommended)
```bash
docker compose up -d db
alembic upgrade head
```

### 3. Alternative Setup (If Docker Is Unavailable on macOS)
1. Install **Postgres.app** (includes PostGIS) or Homebrew PostgreSQL + PostGIS:
   ```bash
   brew install postgresql@16 postgis
   brew services start postgresql@16
   ```
2. Create the database and enable PostGIS:
   ```sql
   CREATE USER ruralfreight WITH PASSWORD 'ruralfreight';
   CREATE DATABASE ruralfreight OWNER ruralfreight;
   \c ruralfreight
   CREATE EXTENSION IF NOT EXISTS postgis;
   ```
3. Run migrations:
   ```bash
   alembic upgrade head
   ```

### 4. Run Development Server
```bash
uvicorn app.main:app --reload --port 8000
```
- Swagger UI: `http://127.0.0.1:8000/docs`
- Liveness: `GET /api/v1/health`
- Readiness (DB + PostGIS check): `GET /api/v1/ready`

### 5. Quality Checks
```bash
pytest
ruff check .
mypy app
```

### 6. Backup & Restore (PostgreSQL + PostGIS)
```bash
# Backup
pg_dump -Fc -U ruralfreight -d ruralfreight -f ruralfreight_backup.dump

# Restore
pg_restore -U ruralfreight -d ruralfreight --clean --if-exists ruralfreight_backup.dump
```
