# GeoShield — User Guide

This guide walks through each of the 11 operational modules in the GeoShield Holographic Command Centre.

## 1. Overview Dashboard
- View 6 live database KPIs: Total Incidents, Active/Monitoring, Critical Locations, High/Critical Districts, Emergency Resources, and DBSCAN Hotspots.
- Inspect the Krishna–Godavari situational map, incident category bar chart, risk tier donut chart, district summary table, and recent activity feed.
- A visible **`DEMO DATA ACTIVE`** banner indicates when synthetic academic demonstration records are present.

## 2. Live GIS Map
- Switch between **Dark Command Street Map**, **OpenStreetMap Standard**, **NASA GIBS VIIRS Satellite**, and **OpenTopoMap Relief**.
- Toggle individual layers in the left GIS Layer Controls panel: District Boundaries, Risk Zone Shading, Pulsating Incident Markers, Emergency Resources, Intensity Heatmap, DBSCAN Hotspot Clusters, and Live USGS Seismic Overlay.
- Use the top search bar to fly directly to any district, incident, or emergency facility.
- Click anywhere on the map to read exact WGS84 coordinates and click **Register Incident at (lat, lon)** to launch the pre-filled registration modal.
- Click **Folium** to open a standalone interactive Python-generated Folium HTML map.

## 3. Incident Management
- Search by keyword or filter by District, Category (Flood, Cyclone, Landslide, Drought, Earthquake, Fire, Other), Severity, and Status.
- Click **Register Incident** to add a new record using either manual coordinate entry or the embedded interactive map picker. GeoShield automatically assigns the parent district using Shapely point-in-polygon matching and recalculates risk scores.
- Inspect full metadata (Eye icon), edit records (Pencil icon), or permanently delete records with confirmation (Trash icon).

## 4. Risk Intelligence
- Review district-level 0–100 explainable risk scores (`Low: 0–24`, `Moderate: 25–44`, `High: 45–69`, `Critical: 70–100`).
- Expand each district card's **Contributing Factors** table to see raw values, normalized scores, effective weights, and weighted contributions. Notice how unavailable live environmental telemetry is transparently marked `N/A` and its weight re-normalized without fabrication.
- Click **Configure Weights & Thresholds** to adjust scoring weights or tier thresholds and immediately persist + recalculate across all districts.

## 5. Hotspot Analysis
- Adjust DBSCAN spherical search radius (`eps` in km) and minimum points per cluster (`min_samples`), or filter by hazard category and district.
- Examine the live Intensity Heatmap combined with dashed violet DBSCAN cluster circles, cluster summary table, district concentration density per 1,000 km², and 30-day trend comparison.

## 6. Emergency Resources
- Manage Hospitals, Medical Centres, Shelters, Relief Centres, Fire Stations, and Emergency Response Facilities.
- Monitor real-time available vs. total capacity bars and toggle the embedded facility map.

## 7. Geographic Data Import
- Upload `.csv`, `.geojson`, `.json`, or `.zip` (Shapefile) files (sample files provided in `data/sample/sample_incidents.csv` and `data/sample/sample_incidents.geojson`).
- Inspect auto-detected columns, coordinate/geometry errors, warnings, and the 15-row preview table.
- Adjust field mappings if needed, click **Confirm & Import to Database**, and immediately view the imported points on the Live GIS Map.

## 8. Analytics and Reports
- Filter trends, district comparisons, and capacity charts by District, Category, and Severity.
- Click **Download PDF Report**, **Export Excel**, or **Export CSV** to generate and download filtered reports containing charts, tables, data sources, methodology, and limitations.

## 9. Data Sources, Settings & About Project
- Inspect licensing, attribution, and offline fallback guarantees across all 13 open GIS data sources and test the live USGS earthquake feed.
- Check live backend health, active database dialect, and the database audit trail under **Settings**.
- Review academic submission metadata under **About Project**.
