# GeoShield — System Architecture

## 1. Architectural Overview
GeoShield follows a decoupled **3-tier full-stack geospatial architecture**:
1. **Presentation Layer (React 18 + TypeScript + Vite + Tailwind CSS):** Renders the 11-module holographic GIS command centre, Leaflet/React-Leaflet interactive maps, heatmap overlays, Recharts analytical dashboards, and validated forms.
2. **Application & Geospatial Intelligence Layer (FastAPI + Python 3.12):** Exposes versioned REST APIs (`/api/v1/*`) with Pydantic v2 validation, Shapely/GeoPandas spatial matching & dataset parsing, explainable multi-factor risk scoring, scikit-learn Haversine DBSCAN clustering, and ReportLab/Matplotlib/OpenPyXL report generation.
3. **Persistence & External Data Layer (PostgreSQL + PostGIS / SQLite Fallback):** Persists relational and spatial entities via SQLAlchemy 2.0 + GeoAlchemy2, managed with Alembic migrations, while consuming permitted open tile and GeoJSON feeds (OpenStreetMap, NASA GIBS, OpenTopoMap, USGS) with automatic local fallbacks.

## 2. High-Level System Architecture Diagram

```mermaid
flowchart TB
    subgraph Client["Frontend — React + TypeScript + Vite (Port 5173)"]
        UI["Holographic Command UI (11 Modules)"]
        MAP["Leaflet + React-Leaflet + HeatLayer"]
        CHARTS["Recharts Analytics Visualizations"]
        API_CLIENT["Typed Fetch API Client (src/lib/api.ts)"]
        UI --> MAP
        UI --> CHARTS
        UI --> API_CLIENT
    end

    subgraph External["Free & Open External GIS Sources (Optional / Fallback Ready)"]
        OSM["OpenStreetMap / CARTO Dark Tiles"]
        GIBS["NASA GIBS VIIRS Satellite WMTS"]
        USGS["USGS Earthquake GeoJSON Feed"]
    end

    subgraph Server["Backend — FastAPI + Python 3.12 (Port 8000)"]
        ROUTER["FastAPI REST Router (/api/v1/*)"]
        SEC["Security & Validation (Pydantic, Sanitization, API Key)"]
        GEO["Geo Service (Shapely, GeoPandas, Folium)"]
        RISK["Explainable Risk Engine (0-100 Scoring)"]
        DBSCAN["Hotspot Engine (scikit-learn Haversine DBSCAN)"]
        REPORTS["Report Engine (ReportLab PDF, Matplotlib, OpenPyXL, CSV)"]
        ROUTER --> SEC
        ROUTER --> GEO
        ROUTER --> RISK
        ROUTER --> DBSCAN
        ROUTER --> REPORTS
    end

    subgraph Storage["Database & File Storage"]
        DB[("PostgreSQL + PostGIS\nor Local SQLite Fallback")]
        FILES["data/sample/ & data/imported/"]
    end

    MAP -.-> OSM
    MAP -.-> GIBS
    API_CLIENT <-->|"JSON / Multipart / Binary Downloads"| ROUTER
    ROUTER -.-> USGS
    GEO --> DB
    GEO --> FILES
    RISK --> DB
    DBSCAN --> DB
    REPORTS --> DB
```

## 3. Data Flow Diagram (Geographic Data Import & Risk Pipeline)

```mermaid
sequenceDiagram
    actor Analyst as GIS Analyst
    participant FE as React Frontend
    participant API as FastAPI Backend
    participant GEO as GeoPandas / Shapely
    participant DB as SQLite / PostGIS DB
    participant RISK as Explainable Risk Engine

    Analyst->>FE: Upload CSV / GeoJSON / JSON / Shapefile ZIP
    FE->>API: POST /api/v1/datasets/upload (multipart/form-data)
    API->>GEO: Parse file, validate WGS84 coordinates & geometry
    GEO-->>API: Columns, auto-detected mapping, errors, warnings, preview
    API->>DB: Insert Dataset metadata (status=Previewed)
    API-->>FE: Return preview + validation diagnostics
    Analyst->>FE: Review errors, adjust field mapping, click Confirm
    FE->>API: POST /api/v1/datasets/{id}/confirm
    API->>GEO: Shapely point-in-polygon district matching per record
    API->>DB: Persist Incident records + update Dataset status
    API->>RISK: Recalculate affected district risk scores
    RISK->>DB: Persist updated RiskAssessment snapshots + AuditLog
    API-->>FE: Return import summary -> Display live on GIS Map
```

## 4. Security & Reliability Design
- **Input & Coordinate Validation:** Strict Pydantic v2 validation rejects NaN, out-of-range latitude (`[-90, 90]`), and out-of-range longitude (`[-180, 180]`) with HTTP `422`.
- **Upload Hardening:** Enforces extension allowlist (`.csv`, `.geojson`, `.json`, `.zip`), filename sanitization (stripping path traversal), zip-slip validation on shapefile archives, and configurable file size limits (`15 MB` default).
- **SQL Injection & XSS Protection:** Parameterized SQLAlchemy ORM queries exclusively; script tags stripped from persisted free-text inputs; React escapes rendered text automatically.
- **Zero Hardcoded Secrets:** Database URLs and optional `GEOSHIELD_API_KEY` protection are injected strictly via environment variables.
