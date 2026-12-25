# GeoShield — Database Design

## 1. Dual-Engine Spatial Persistence Strategy
GeoShield is designed with **SQLAlchemy 2.0 + GeoAlchemy2 + Alembic** to run seamlessly on:
- **PostgreSQL 16 + PostGIS 3.4 (Production / Spatial GIS Mode):** Enabled by setting `DATABASE_URL=postgresql+psycopg2://...` (a ready-to-use `docker-compose.yml` is included). Automatically enables `CREATE EXTENSION IF NOT EXISTS postgis` and maps `geom` columns to native `Geometry(POINT/GEOMETRY, srid=4326)` types.
- **SQLite 3 Local Fallback (Default Zero-Setup Mode):** Automatically runs locally at `data/geoshield.db` with `PRAGMA foreign_keys=ON` and `WAL` journaling enabled, storing normalized `geojson_geometry` and `geom_wkt` (`POINT(lon lat)`) fields paired with Shapely spatial operations.

## 2. Entity-Relationship Diagram

```mermaid
erDiagram
    DISTRICTS ||--o{ INCIDENTS : "contains"
    DISTRICTS ||--o{ EMERGENCY_RESOURCES : "hosts"
    DISTRICTS ||--o{ RISK_ASSESSMENTS : "evaluated_in"
    DATASETS ||--o{ INCIDENTS : "imported_into"
    RISK_RULES ||--o{ RISK_ASSESSMENTS : "governs"

    DISTRICTS {
        int id PK
        string code UK
        string name UK
        string state
        string region
        float centroid_lat
        float centroid_lon
        float area_sq_km
        int population
        float elevation_m
        float coastal_exposure
        float river_basin_exposure
        float baseline_exposure_index
        text geojson_geometry
        geometry geom
        boolean is_demo_data
    }

    INCIDENTS {
        int id PK
        string incident_code UK
        string name
        string category
        float latitude
        float longitude
        int district_id FK
        string district_name
        datetime occurred_at
        string severity
        int severity_score
        string status
        text description
        string data_source
        int affected_population
        boolean is_demo_data
        int dataset_id FK
        string geom_wkt
        geometry geom
    }

    EMERGENCY_RESOURCES {
        int id PK
        string resource_code UK
        string name
        string category
        float latitude
        float longitude
        int district_id FK
        string district_name
        int capacity
        int available_capacity
        string status
        string contact_info
        string address
        boolean is_demo_data
        string geom_wkt
        geometry geom
    }

    DATASETS {
        int id PK
        string filename
        string stored_path
        string file_format
        int total_rows
        int imported_rows
        int error_rows
        int warning_count
        text field_mapping
        text validation_summary
        string status
        datetime created_at
    }

    RISK_RULES {
        int id PK
        string name UK
        boolean is_active
        float weight_frequency
        float weight_severity
        float weight_recency
        float weight_exposure
        float weight_environmental
        float low_max
        float moderate_max
        float high_max
        float critical_max
        int recency_window_days
    }

    RISK_ASSESSMENTS {
        int id PK
        int district_id FK
        int rule_id FK
        float risk_score
        string risk_level
        float frequency_score
        float severity_score
        float recency_score
        float exposure_score
        float environmental_score
        int incident_count
        int active_incident_count
        text data_availability
        text explanation
        datetime calculated_at
    }

    USERS {
        int id PK
        string username UK
        string full_name
        string role
        string email
        boolean is_active
    }

    AUDIT_LOGS {
        int id PK
        string action
        string entity_type
        string entity_id
        string actor
        text details
        datetime created_at
    }
```

## 3. Integrity Constraints & Indexes
- **Coordinate Bounds (`CHECK` constraints):** `latitude BETWEEN -90.0 AND 90.0`, `longitude BETWEEN -180.0 AND 180.0` on both `incidents` and `emergency_resources`.
- **Severity Bounds (`CHECK` constraint):** `severity_score BETWEEN 1 AND 4` on `incidents`.
- **Composite Indexes:**
  - `ix_incidents_category_status (category, status)` for filtered command views.
  - `ix_incidents_district_time (district_id, occurred_at)` for temporal district analytics.
  - `ix_incidents_coords (latitude, longitude)` for fast bounding-box spatial queries.
  - `ix_resources_category_district (category, district_id)` for emergency facility lookup.
- **Database Migrations:** Managed via Alembic (`backend/alembic.ini`, `backend/alembic/env.py`, and `backend/alembic/versions/0001_initial_schema.py`).
