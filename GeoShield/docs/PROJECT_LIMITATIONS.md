# GeoShield — Project Limitations & Responsible GIS Statement

As an academic B.Tech Computer Science and Engineering project, **GeoShield** explicitly documents its technical boundaries and scientific limitations:

1. **Synthetic Demonstration Records (`DEMO DATA`):**
   - The seeded Krishna–Godavari incidents (`GS-DEMO-*`) and emergency facilities (`GS-RES-*`) are synthetic academic demonstration records created to validate GIS analytics, clustering, and reporting workflows.
   - All demo records carry `is_demo_data = true` and visible UI badges. They are intended strictly for academic demonstration and evaluation rather than real-world emergency dispatch.

2. **Historical Risk Classification vs. Real-Time Disaster Forecasting:**
   - The Risk Intelligence engine computes transparent, rule-based historical and static geographic exposure scores (`0–100`).
   - It is not a numerical weather prediction (NWP), hydrological runoff model, or seismic forecast. Official advisories from IMD, CWC, and NDMA remain the authoritative reference during real disaster events.

3. **Unavailability of Live Environmental Sensor Telemetry:**
   - Local deployments do not receive live proprietary river-gauge or weather-station streams. Rather than fabricating rainfall, wind speed, or soil moisture readings, GeoShield explicitly marks live environmental telemetry as unavailable and dynamically re-normalizes remaining indicator weights.

4. **Historical Hotspot Clustering Interpretation:**
   - DBSCAN identifies spatial concentrations of previously recorded incidents. Historical spatial density does not automatically guarantee or predict future disaster locations.

5. **Simplified Administrative Boundaries:**
   - The bundled Krishna–Godavari district GeoJSON polygons are simplified open reference polygons derived from Natural Earth / geoBoundaries extents for fast offline local demonstration and are not legally binding cadastral boundaries.

6. **Database Deployment Mode:**
   - By default, GeoShield runs on SQLite with Shapely/GeoPandas geometry processing so the application runs immediately without requiring a pre-installed database server. Production multi-user deployments can enable PostgreSQL + PostGIS via `docker-compose.yml` and `DATABASE_URL`.

7. **External Tile & Feed Connectivity:**
   - OpenStreetMap tiles, NASA GIBS WMTS imagery, and the USGS Earthquake GeoJSON feed require internet connectivity. When offline or rate-limited, GeoShield gracefully falls back to local database geometries and displays offline notices without inventing data.
