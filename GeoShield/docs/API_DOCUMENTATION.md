# GeoShield — REST API Documentation

**Base URL:** `http://127.0.0.1:8000/api/v1`  
**Interactive OpenAPI (Swagger UI):** `http://127.0.0.1:8000/docs`  
**ReDoc Documentation:** `http://127.0.0.1:8000/redoc`

When `GEOSHIELD_API_KEY` is configured in the environment, all mutating endpoints (`POST`, `PUT`, `DELETE`) require the `X-API-Key` HTTP header.

---

## 1. System & Health
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/health` | Returns backend health status, active database dialect (`sqlite` or `postgresql+postgis`), and live table counts. |

## 2. Overview Dashboard
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/dashboard/summary` | Returns database-driven KPIs, DEMO DATA counts, category distribution, risk distribution, district statistics, DBSCAN hotspot summary, and recent activity. |

## 3. Districts & Boundaries
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/districts` | Lists all 8 Krishna–Godavari districts with geometry, exposure indices, incident/resource counts, and latest risk scores. |
| `GET` | `/api/v1/districts/geojson` | Returns an RFC 7946 `FeatureCollection` of all district boundary polygons with risk properties. |

## 4. Incident Management (CRUD + Spatial Filters)
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/incidents` | Paginated list supporting `search`, `category`, `severity`, `status`, `district`, `min_lat`, `max_lat`, `min_lon`, `max_lon`, `page`, `page_size`. |
| `GET` | `/api/v1/incidents/{id}` | Retrieve single incident detail (`404` if not found). |
| `POST` | `/api/v1/incidents` | Create incident, validate coordinates (`422` if invalid), auto-match district via Shapely, and refresh risk scores. |
| `PUT` | `/api/v1/incidents/{id}` | Update incident fields, re-match district if coordinates changed, and refresh risk scores. |
| `DELETE` | `/api/v1/incidents/{id}` | Delete incident, record audit entry, and refresh risk scores. |

## 5. Emergency Resources
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/resources` | Paginated facility list with `search`, `category`, `district`, `status` filters. |
| `POST` | `/api/v1/resources` | Add emergency facility with coordinate validation and automatic district matching. |
| `PUT` | `/api/v1/resources/{id}` | Update facility attributes, capacity, or operational status. |
| `DELETE` | `/api/v1/resources/{id}` | Delete facility and log audit record. |

## 6. Risk Intelligence Engine
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/risk/assessments` | Returns active risk rule, district-wise 0–100 explainable risk scores, contributing factors, data availability flags, and forecasting disclaimer. |
| `POST` | `/api/v1/risk/calculate` | Recalculates and persists fresh `RiskAssessment` records for all districts. |
| `GET` | `/api/v1/risk/rules` | Returns active risk weights and threshold boundaries. |
| `PUT` | `/api/v1/risk/rules` | Updates weights and thresholds (enforces strictly increasing `low_max < moderate_max < high_max <= critical_max`) and recalculates all scores. |

## 7. Hotspot Analysis
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/hotspots` | Executes spherical Haversine DBSCAN clustering. Query params: `eps_km` (1–250, default 28), `min_samples` (2–20, default 2), `category`, `district`, `days_window`. Returns clusters, heatmap points, district density per 1,000 km², and 30-day trend comparison. |

## 8. Geographic Data Import
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/v1/datasets/upload` | Multipart upload of `.csv`, `.geojson`, `.json`, or `.zip` (Shapefile). Validates syntax, geometry, and coordinates; returns preview, detected column mapping, errors, and warnings. |
| `POST` | `/api/v1/datasets/{id}/confirm` | Applies user-confirmed field mapping, persists valid rows as incidents, updates dataset history, and refreshes risk scores. |
| `GET` | `/api/v1/datasets` | Returns full dataset import history with validation summaries. |

## 9. Analytics, Reports & Interactive Map Export
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/analytics` | Filtered time-series trends, district comparisons, category/severity distributions, resource capacities, and hotspot summary. |
| `GET` | `/api/v1/reports/export/csv` | Downloads UTF-8 BOM CSV of filtered incidents. |
| `GET` | `/api/v1/reports/export/excel` | Downloads 4-sheet formatted Excel workbook (`.xlsx`). |
| `GET` | `/api/v1/reports/export/pdf` | Downloads ReportLab PDF analytical report with embedded Matplotlib charts, tables, data sources, methodology, and limitations. |
| `GET` | `/api/v1/map/folium` | Serves a standalone interactive Folium HTML map with boundaries, incident markers, and intensity heatmap. |

## 10. Data Sources, Search & Settings
| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/v1/datasources` | Returns catalog of all 13 open geographic data sources with licenses and fallbacks. |
| `GET` | `/api/v1/datasources/usgs-earthquakes` | Fetches live India/Bay of Bengal earthquakes from USGS GeoJSON feed (graceful offline fallback). |
| `GET` | `/api/v1/datasources/geocode?q=...` | Instant local geographic search across districts, incidents, and emergency facilities. |
| `GET` | `/api/v1/settings/audit-logs` | Returns recent database audit log entries. |
| `POST` | `/api/v1/settings/reseed-demo` | Idempotently verifies/restores Krishna–Godavari synthetic demonstration data. |
