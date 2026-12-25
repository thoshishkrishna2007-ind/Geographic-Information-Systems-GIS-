# GeoShield — Project Overview

## 1. Academic Identification
- **Project Title:** GeoShield — Geospatial Disaster Intelligence & Emergency Response Platform
- **Student Name:** V. Thoshish Krishna
- **Roll Number:** 258P1A05G4
- **Branch & Year:** B.Tech Computer Science and Engineering (Second Year)
- **Institution:** Aditya College of Engineering, Madanapalle
- **Primary Domain:** Geographic Information Systems (GIS), Disaster Management, Geospatial Intelligence, Emergency Response

## 2. Problem Statement
Regional disaster management teams frequently rely on fragmented spreadsheets, disconnected maps, and static reports to coordinate responses to floods, cyclones, landslides, droughts, earthquakes, and urban fires. Without a unified spatial intelligence platform, decision-makers struggle to:
- Visualize multi-hazard incidents alongside administrative boundaries and emergency facility capacities in real time.
- Validate and ingest external geographic datasets (CSV, GeoJSON, Shapefiles) cleanly without corrupt coordinates.
- Quantify district-level historical risk transparently without black-box scores or fabricated environmental data.
- Detect geographic concentrations (hotspots) quantitatively using spherical distance clustering.
- Generate reproducible analytical reports (PDF, Excel, CSV) filtered by geography and hazard type.

## 3. Objectives & Scope
GeoShield solves these challenges through a modular, open-source, locally deployable full-stack platform:
1. **Unified Spatial Command Centre:** A holographic dark-navy GIS interface engineered for clarity, contrast, and responsive access on desktop, tablet, and mobile viewports.
2. **Real Geospatial Processing:** Uses Shapely point-in-polygon district matching, GeoPandas shapefile ingestion, Haversine spherical DBSCAN clustering, Leaflet heatmaps, and Folium interactive exports.
3. **Explainable Risk Intelligence:** Calculates transparent 0–100 district risk scores from recorded incident frequency, severity, recency decay, and basin/coastal exposure, with user-configurable weights and thresholds.
4. **Regional Demonstration (Andhra Pradesh — Krishna–Godavari Basin):** Demonstrates end-to-end capabilities across 8 key districts/regions: **Vijayawada, Guntur, Krishna, Eluru, Rajamahendravaram, East Godavari, West Godavari, and Konaseema**.
5. **Scientific & Academic Integrity:** Clearly flags all synthetic demonstration incidents and emergency facilities as `DEMO DATA`, never labels standard street maps as satellite imagery, and explicitly distinguishes historical risk classification from meteorological disaster forecasting.
