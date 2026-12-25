# GeoShield — Academic Project Blueprint

## 1. Project Identity
- **Title:** GeoShield — Geospatial Disaster Intelligence & Emergency Response Platform
- **Author:** V. Thoshish Krishna (`258P1A05G4`)
- **Program:** B.Tech Computer Science and Engineering (Second Year)
- **Institution:** Aditya College of Engineering, Madanapalle

## 2. End-to-End Application Workflow Diagram

```mermaid
flowchart LR
    A["1. Data Ingestion\n(Manual Entry / CSV / GeoJSON / Shapefile ZIP)"] --> B["2. Spatial Validation\n(WGS84 Bounds + Shapely Point-in-Polygon)"]
    B --> C["3. Spatial Database\n(PostgreSQL+PostGIS / SQLite Fallback)"]
    C --> D["4. Risk Intelligence\n(Explainable 0-100 Scoring)"]
    C --> E["5. Hotspot Detection\n(Haversine DBSCAN + Heatmaps)"]
    C --> F["6. Resource Coordination\n(Hospitals, Shelters, Relief Hubs)"]
    D --> G["7. Holographic GIS Command UI\n(Leaflet + Recharts + Filters)"]
    E --> G
    F --> G
    G --> H["8. Exportable Reports\n(ReportLab PDF, Excel, CSV, Folium)"]
```

## 3. Staged Engineering Delivery Matrix

| Stage | Milestone | Key Deliverables Implemented |
| :--- | :--- | :--- |
| **Stage 1** | Workspace, Architecture & DB | Project directory tree, Python 3.12 venv, npm dependencies, `.env.example`, `docker-compose.yml`, SQLAlchemy/GeoAlchemy2 models, Alembic migrations |
| **Stage 2** | Backend APIs & GIS Engine | FastAPI `/api/v1/*` routes, Pydantic v2 validation, Shapely district matching, GeoPandas Shapefile/CSV/GeoJSON importer, Folium map export |
| **Stage 3** | Holographic Design System | Midnight-navy glassmorphism UI, cyan/turquoise/violet palette, responsive sidebar & top command bar, shadcn/ui primitives, Framer Motion transitions |
| **Stage 4** | Interactive GIS Integration | Multi-basemap Leaflet map (Dark Street, OSM Standard, NASA GIBS Satellite, OpenTopoMap), layer controls, pulsating markers, geographic search, WGS84 cursor readout |
| **Stage 5** | Risk, Hotspots & Resources | Explainable 0–100 risk engine with configurable weights/thresholds, Haversine DBSCAN clustering & heatmaps, full Emergency Resource CRUD |
| **Stage 6** | Analytics & Reports | Recharts dashboards, ReportLab PDF with embedded Matplotlib charts, 4-sheet OpenPyXL Excel workbook, UTF-8 CSV export |
| **Stage 7** | Full-Stack Integration | Live API connectivity across all 11 modules, automatic risk refresh on CRUD/import, URL deep-link tab routing |
| **Stage 8** | Testing & QA Validation | 12/12 Pytest passing, Ruff 0 errors, TypeScript 0 errors, ESLint 0 errors, Vite production build verified |
| **Stage 9** | Docs, Screenshots & Packaging | 11 Markdown docs with Mermaid diagrams, 10 live application screenshots, sample exported reports, clean source-code ZIP archive |
