# GeoShield — Open Geographic Data Sources & Licensing

GeoShield uses **exclusively free and open-source geographic datasets, public map services, and verifiable reference boundaries**. No paid APIs, commercial subscriptions, or hardcoded API keys are required.

| # | Data Source | Category | Integration Mode | License / Terms | Local Offline Fallback |
| :- | :--- | :--- | :--- | :--- | :--- |
| 1 | **OpenStreetMap (OSM)** | Base Street Cartography | Live Leaflet Tile Layer (Standard + CARTO Dark Street) | ODbL 1.0 (`© OpenStreetMap contributors`) | Local district GeoJSON vector canvas |
| 2 | **NASA GIBS** | Earth Observation Satellite Imagery | Live Public WMTS Tile Layer (VIIRS True Color) | Public Domain (NASA EOSDIS) | Falls back cleanly to dark vector basemap |
| 3 | **Natural Earth** | Administrative & Physical Vectors | Reference administrative extents | Public Domain | Bundled `krishna_godavari_districts.geojson` |
| 4 | **geoBoundaries** | ADM2 Administrative Polygons | Simplified Krishna–Godavari 8-district polygons + importable GeoJSON/SHP | CC BY 4.0 (Runfola et al., 2020) | Bundled 8-district GeoJSON boundaries |
| 5 | **USGS Earthquake Hazards** | Real-Time Seismic GeoJSON | Live optional backend feed filtered for India / Bay of Bengal | Public Domain (U.S. Government) | Returns offline notice without fabricating events |
| 6 | **NASA Earthdata** | Remote Sensing & Precipitation | Importable CSV/GeoJSON (Optional free user login) | NASA Open Data Policy | Manual file upload via Data Import module |
| 7 | **Copernicus Data Space (ESA)** | Sentinel-1 SAR / Sentinel-2 Flood Layers | Importable derived GeoJSON / Shapefile ZIP | Copernicus Open Access | Upload derived flood extents via Data Import |
| 8 | **Humanitarian Data Exchange (HDX)** | Humanitarian & Disaster Datasets | Direct CSV / GeoJSON / Shapefile ZIP upload | Per-dataset Open License (CC BY / ODbL) | Bundled `data/sample/` demonstration files |
| 9 | **India-WRIS** | River Basin Hydrology Reference | Basin context & importable CSV datasets | GODL — India | Static river-basin exposure attributes |
| 10 | **Central Water Commission (CWC)** | Flood Forecasting Station Context | Barrage reference locations (Prakasam, Dowleswaram) | Public Government Advisory Data | Synthetic demo scenarios tagged `DEMO DATA` |
| 11 | **NDMA** | National Disaster Taxonomy | Standardized hazard & facility categories | Public Government Information | Built-in NDMA-aligned taxonomy |
| 12 | **ISRO Bhuvan** | Indian Thematic & Satellite GIS | Importable permitted GeoJSON / Shapefile layers | NRSC / ISRO Bhuvan Terms | Local AP boundaries & NASA GIBS open imagery |
| 13 | **IMD** | Cyclone & Rainfall Reference | Basin hazard context & CSV/JSON ingestion | Public Meteorological Data | Missing live telemetry explicitly flagged (never fabricated) |

## Cartographic & Data Ethics Commitments
- **Accurate Imagery Labeling:** Ordinary OpenStreetMap street layers are explicitly labeled as street maps and are never falsely labeled as satellite imagery; only NASA GIBS VIIRS WMTS is labeled as satellite imagery.
- **Transparent Synthetic Demonstration Data:** The 31 seeded incidents (`GS-DEMO-*`) and 16 seeded emergency facilities (`GS-RES-*`) across the Krishna–Godavari region carry `is_demo_data = true` in the database and display visible `DEMO DATA` badges across the UI and exported reports.
