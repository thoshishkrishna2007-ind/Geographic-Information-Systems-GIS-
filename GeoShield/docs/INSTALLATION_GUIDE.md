# GeoShield — Installation & Local Setup Guide

## 1. Prerequisites
- **Python 3.12+** (tested with CPython 3.12.13 via `uv`)
- **Node.js 20+** and **npm 10+**
- *(Optional)* **Docker Desktop** or local **PostgreSQL 16 + PostGIS 3.4**

---

## 2. Backend Setup (FastAPI + GIS Engine)

```powershell
cd GeoShield\backend

# Create Python 3.12 virtual environment (already pre-created in workspace)
uv venv --python 3.12 .venv

# Install pinned dependencies
uv pip install --python .venv\Scripts\python.exe -r requirements.txt

# Initialize & seed the local SQLite database (optional — also runs automatically on startup)
.\.venv\Scripts\python.exe ..\scripts\seed_db.py

# Start the FastAPI server
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
```
Verify backend health at `http://127.0.0.1:8000/api/v1/health` and interactive OpenAPI Swagger docs at `http://127.0.0.1:8000/docs`.

---

## 3. Optional PostgreSQL + PostGIS Database Setup

GeoShield automatically falls back to local SQLite (`data/geoshield.db`) with full Shapely spatial operations when PostgreSQL is not configured. To switch to **PostgreSQL + PostGIS**:

1. Start the PostGIS container using the bundled Docker Compose file:
   ```powershell
   cd GeoShield
   docker compose up -d
   ```
2. Copy `.env.example` to your local environment configuration and set `DATABASE_URL`:
   ```powershell
   $env:DATABASE_URL="postgresql+psycopg2://geoshield:geoshield_dev_pass@localhost:5432/geoshield"
   ```
3. Apply Alembic migrations and seed demonstration data:
   ```powershell
   cd GeoShield\backend
   .\.venv\Scripts\alembic.exe upgrade head
   .\.venv\Scripts\python.exe ..\scripts\seed_db.py
   ```

---

## 4. Frontend Setup (React + TypeScript + Vite)

```powershell
cd GeoShield\frontend

# Install Node dependencies (already pre-installed in workspace)
npm install

# Run development server (hot reload)
npm run dev

# Or build production bundle
npm run build
```
Open `http://127.0.0.1:5173` in your browser.

---

## 5. Running Automated Tests & Quality Checks

```powershell
# Backend Pytest suite + Ruff linter
cd GeoShield
.\backend\.venv\Scripts\pytest.exe tests -v
.\backend\.venv\Scripts\ruff.exe check backend\app tests

# Frontend TypeScript check + ESLint + Vite build
cd GeoShield\frontend
npm run typecheck
npm run lint
npm run build
```
