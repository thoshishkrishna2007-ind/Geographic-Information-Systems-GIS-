# GeoShield — Geospatial Disaster Intelligence & Emergency Response Platform

> **Academic Full-Stack GIS Project**  
> **Student:** V. Thoshish Krishna (Roll No: `258P1A05G4`)  
> **Branch & Year:** B.Tech Computer Science and Engineering — Second Year  
> **Institution:** Aditya College of Engineering, Madanapalle  
> **Domain:** Geographic Information Systems (GIS), Disaster Management, Geospatial Intelligence, Emergency Response

---

## Overview

**GeoShield** is a full-stack, locally runnable GIS disaster intelligence and emergency response command centre built exclusively with free and open-source technologies. It integrates interactive multi-layer web cartography, spatial database management (PostgreSQL/PostGIS with automatic SQLite local fallback), explainable multi-factor risk classification, spherical DBSCAN hotspot clustering, emergency resource mapping, multi-format geographic data import, and publication-grade PDF/Excel/CSV reporting.

The platform is demonstrated across **Andhra Pradesh and the Krishna–Godavari River Basin** (Vijayawada, Guntur, Krishna, Eluru, Rajamahendravaram, East Godavari, West Godavari, and Konaseema). All synthetic sample incidents and demonstration emergency facilities are explicitly tagged as **`DEMO DATA`**.

---

## Implemented Modules

1. **Overview Dashboard** — 100% database-driven KPIs, category distribution, risk tier breakdown, district statistics, hotspot summary, recent activity feed, and live situational map.
2. **Live GIS Map** — Multi-layer Leaflet/React-Leaflet command map with OpenStreetMap, Dark Street Cartography, NASA GIBS VIIRS Satellite Imagery, OpenTopoMap, holographic district boundaries, risk shading, pulsating incident markers, emergency facilities, smooth intensity heatmaps, DBSCAN clusters, optional USGS seismic overlay, geographic search, WGS84 cursor coordinates, and Folium HTML map export.
3. **Incident Management** — Full CRUD with search, multi-attribute & spatial bounding-box filters, clickable map coordinate picker, automatic Shapely point-in-polygon district matching, detail inspector, and delete confirmation.
4. **Risk Intelligence** — Transparent 0–100 explainable risk engine combining incident frequency, severity, recency decay, and geographic exposure with configurable weights & thresholds (`Low: 0–24`, `Moderate: 25–44`, `High: 45–69`, `Critical: 70–100`) and explicit non-fabrication of unavailable environmental telemetry.
5. **Hotspot Analysis** — Real scikit-learn DBSCAN clustering using spherical Haversine distance (`eps_km`, `min_samples`), density heatmaps, district concentration per 1,000 km², and 30-day temporal comparisons.
6. **Emergency Resources** — Full CRUD & map display for Hospitals, Medical Centres, Shelters, Relief Centres, Fire Stations, and Emergency Response Facilities with capacity utilization tracking.
7. **Geographic Data Import** — Upload `.csv`, `.geojson`, `.json`, or `.zip` (ESRI Shapefile) files with record preview, automatic column detection, interactive field mapping, coordinate/geometry validation, error & warning reporting, database persistence, and import history.
8. **Analytics and Reports** — Interactive Recharts analytics + real downloadable **ReportLab PDF** (with embedded Matplotlib charts), multi-sheet **Excel (.xlsx)**, and **CSV** reports.
9. **Data Sources** — Registry of 13 open geographic data sources (OSM, NASA GIBS, Natural Earth, geoBoundaries, USGS, NASA Earthdata, Copernicus, HDX, India-WRIS, CWC, NDMA, Bhuvan, IMD) with license, attribution, and live USGS connectivity check.
10. **Settings & Audit Trail** — Live database diagnostics, demo-seed verification, and immutable audit log viewer.
11. **About Project** — Complete academic dossier, architecture summary, and ethical GIS commitments.

---

## Quick Start (Local Development)

### Prerequisites
- **Python 3.12+** (virtual environment already created in `backend/.venv`)
- **Node.js 20+** and **npm**
- *(Optional)* **Docker** or local **PostgreSQL 16 + PostGIS 3.4** (defaults automatically to local SQLite fallback if PostgreSQL is not configured)

### 1. Start the FastAPI Backend
```powershell
cd GeoShield\backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000 --reload
```
- Interactive Swagger API Docs: `http://127.0.0.1:8000/docs`
- Health Endpoint: `http://127.0.0.1:8000/api/v1/health`

### 2. Start the React + Vite Frontend
```powershell
cd GeoShield\frontend
npm run dev
```
- Open the GeoShield Command Centre at: `http://127.0.0.1:5173`

---

## Project Directory Structure

```text
GeoShield/
├── backend/              # FastAPI REST API, SQLAlchemy/GeoAlchemy2 models, GIS/ML/Report services, Alembic
├── frontend/             # React 18 + TypeScript + Vite + Tailwind CSS + Leaflet + Recharts Holographic UI
├── data/
│   ├── sample/           # Krishna-Godavari GeoJSON boundaries, sample CSV/GeoJSON incidents & JSON resources
│   └── imported/         # Runtime uploaded geographic datasets
├── docs/                 # Complete academic documentation & Mermaid diagrams
├── reports/              # Sample exported PDF, Excel, and CSV reports
├── screenshots/          # Genuine live application screenshots
├── tests/                # Automated Pytest backend & GIS test suite
├── scripts/              # Helper scripts (seeding, server startup, screenshot capture)
├── docker-compose.yml    # Optional PostGIS 16-3.4 database container
├── .env.example          # Environment configuration template
└── README.md
```

---

## Documentation Index

- [Project Overview](docs/PROJECT_OVERVIEW.md)
- [System Architecture](docs/SYSTEM_ARCHITECTURE.md)
- [Database Design](docs/DATABASE_DESIGN.md)
- [API Documentation](docs/API_DOCUMENTATION.md)
- [Data Sources & Licensing](docs/DATA_SOURCES.md)
- [Installation Guide](docs/INSTALLATION_GUIDE.md)
- [User Guide](docs/USER_GUIDE.md)
- [Automated Test Report](docs/TEST_REPORT.md)
- [Project Limitations](docs/PROJECT_LIMITATIONS.md)
- [Project Blueprint](docs/PROJECT_BLUEPRINT.md)
