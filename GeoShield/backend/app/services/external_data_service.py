"""Open geographic data source catalog, attribution registry, and optional live feed loaders."""

from __future__ import annotations

from typing import Any

import httpx

from app.core.config import get_settings

OPEN_DATA_SOURCES: list[dict[str, Any]] = [
    {
        "id": "osm",
        "name": "OpenStreetMap (OSM)",
        "category": "Base Cartography & Street Map",
        "license": "Open Database License (ODbL 1.0)",
        "attribution": "© OpenStreetMap contributors",
        "url": "https://www.openstreetmap.org/copyright",
        "integration_mode": "Live Tile Layer (OpenStreetMap Standard & Dark Holographic Street View)",
        "credentials_required": False,
        "local_fallback": "Built-in district GeoJSON vector canvas when offline",
        "usage_policy": "Standard tile usage policy; street cartography clearly labeled as street map (never falsely labeled as satellite imagery).",
    },
    {
        "id": "nasa-gibs",
        "name": "NASA GIBS (Global Imagery Browse Services)",
        "category": "Earth Observation / Satellite Imagery",
        "license": "Public Domain (NASA EOSDIS Open Data)",
        "attribution": "Imagery courtesy NASA EOSDIS GIBS (VIIRS / MODIS)",
        "url": "https://earthdata.nasa.gov/eosdis/science-system-description/eosdis-components/gibs",
        "integration_mode": "Live Public WMTS Tile Overlay (VIIRS Corrected Reflectance True Color)",
        "credentials_required": False,
        "local_fallback": "Gracefully falls back to OpenStreetMap / dark vector basemap if tiles are unreachable",
        "usage_policy": "Free public WMTS access with NASA EOSDIS attribution.",
    },
    {
        "id": "natural-earth",
        "name": "Natural Earth",
        "category": "Vector Administrative & Physical Boundaries",
        "license": "Public Domain",
        "attribution": "Made with Natural Earth",
        "url": "https://www.naturalearthdata.com/",
        "integration_mode": "Local Verified Reference Polygons (GeoJSON)",
        "credentials_required": False,
        "local_fallback": "Bundled local krishna_godavari_districts.geojson",
        "usage_policy": "Free vector and raster map data for academic and production GIS.",
    },
    {
        "id": "geoboundaries",
        "name": "geoBoundaries (William & Mary geoLab)",
        "category": "Administrative Boundaries (ADM1/ADM2)",
        "license": "CC BY 4.0",
        "attribution": "Runfola et al. (2020) geoBoundaries",
        "url": "https://www.geoboundaries.org/",
        "integration_mode": "Reference ADM2 Extents + Importable GeoJSON/Shapefile ZIP",
        "credentials_required": False,
        "local_fallback": "Bundled Krishna-Godavari 8-district demonstration boundaries",
        "usage_policy": "Open political administrative boundary database; requires CC BY 4.0 attribution.",
    },
    {
        "id": "usgs",
        "name": "USGS Earthquake Hazards Program",
        "category": "Real-Time Seismic Feed",
        "license": "Public Domain (U.S. Government Work)",
        "attribution": "U.S. Geological Survey (USGS)",
        "url": "https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php",
        "integration_mode": "Live Optional GeoJSON Feed (filtered around India / Bay of Bengal)",
        "credentials_required": False,
        "local_fallback": "Returns local empty/fallback notice when offline without fabricating seismic events",
        "usage_policy": "Free real-time GeoJSON summaries; no API key required.",
    },
    {
        "id": "nasa-earthdata",
        "name": "NASA Earthdata",
        "category": "Remote Sensing & Precipitation Archive",
        "license": "NASA Open Data Policy",
        "attribution": "NASA Earth Science Data Systems",
        "url": "https://www.earthdata.nasa.gov/",
        "integration_mode": "Importable GeoJSON / CSV External Datasets (Optional Earthdata Login)",
        "credentials_required": True,
        "local_fallback": "Manual CSV/GeoJSON upload via Geographic Data Import module",
        "usage_policy": "Free registration required for bulk granule downloads; GeoShield never hardcodes credentials.",
    },
    {
        "id": "copernicus",
        "name": "Copernicus Data Space Ecosystem (ESA)",
        "category": "Sentinel-1 SAR Flood & Sentinel-2 Optical Data",
        "license": "Copernicus Open Access Data Policy",
        "attribution": "Contains modified Copernicus Sentinel data",
        "url": "https://dataspace.copernicus.eu/",
        "integration_mode": "Importable Derived Flood Extents (GeoJSON / Shapefile ZIP)",
        "credentials_required": True,
        "local_fallback": "Upload exported Sentinel flood polygons via Geographic Data Import",
        "usage_policy": "Free registration for STAC/API downloads; attribute ESA Copernicus.",
    },
    {
        "id": "hdx",
        "name": "Humanitarian Data Exchange (HDX / OCHA)",
        "category": "Humanitarian & Disaster Reference Datasets",
        "license": "Dataset-specific Open Licenses (CC BY / ODbL)",
        "attribution": "UN OCHA Humanitarian Data Exchange",
        "url": "https://data.humdata.org/",
        "integration_mode": "Compatible CSV / GeoJSON / Shapefile ZIP Import",
        "credentials_required": False,
        "local_fallback": "Local sample_incidents.csv & sample_incidents.geojson",
        "usage_policy": "Respect per-dataset license terms and humanitarian data sensitivity guidelines.",
    },
    {
        "id": "india-wris",
        "name": "India-WRIS (Water Resources Information System)",
        "category": "Basin Hydrology & River Network Reference",
        "license": "Government Open Data License - India (GODL)",
        "attribution": "Ministry of Jal Shakti / India-WRIS",
        "url": "https://indiawris.gov.in/",
        "integration_mode": "Reference Hydrological Basin Context & CSV Import",
        "credentials_required": False,
        "local_fallback": "Static Krishna-Godavari river-basin exposure attributes in database",
        "usage_policy": "Public Indian hydrological portal for academic and water-basin planning.",
    },
    {
        "id": "cwc",
        "name": "Central Water Commission (CWC) Flood Forecasting",
        "category": "River Gauge & Flood Advisory Reference",
        "license": "Public Government Advisory Data",
        "attribution": "Central Water Commission, Government of India",
        "url": "https://ffs.india-water.gov.in/",
        "integration_mode": "Reference Station Context (Prakasam & Dowleswaram Barrages) + CSV Import",
        "credentials_required": False,
        "local_fallback": "Synthetic DEMO DATA barrage scenarios clearly tagged as demo records",
        "usage_policy": "Official advisories must be consulted directly for operational flood warnings.",
    },
    {
        "id": "ndma",
        "name": "NDMA (National Disaster Management Authority)",
        "category": "Disaster Classification & Emergency Guidelines",
        "license": "Government of India Public Information",
        "attribution": "National Disaster Management Authority (NDMA)",
        "url": "https://ndma.gov.in/",
        "integration_mode": "Hazard Taxonomy Alignment (Flood, Cyclone, Landslide, Drought, Earthquake, Fire)",
        "credentials_required": False,
        "local_fallback": "Built-in standardized hazard categories and emergency resource types",
        "usage_policy": "Public disaster taxonomy and preparedness reference.",
    },
    {
        "id": "bhuvan",
        "name": "ISRO Bhuvan Geo-Platform",
        "category": "Indian Satellite & Thematic GIS Layers",
        "license": "ISRO / NRSC Bhuvan Terms of Use",
        "attribution": "NRSC / ISRO Bhuvan",
        "url": "https://bhuvan.nrsc.gov.in/",
        "integration_mode": "Compatible Thematic Layer Import (GeoJSON / Shapefile ZIP)",
        "credentials_required": True,
        "local_fallback": "Local Andhra Pradesh district polygons & NASA GIBS open imagery",
        "usage_policy": "Use only permitted public OGC WMS/download products with NRSC/ISRO attribution.",
    },
    {
        "id": "imd",
        "name": "India Meteorological Department (IMD)",
        "category": "Cyclone & Rainfall Advisory Reference",
        "license": "Public Government Meteorological Data",
        "attribution": "India Meteorological Department (IMD)",
        "url": "https://mausam.imd.gov.in/",
        "integration_mode": "Reference Cyclone Basin Context + CSV/JSON Ingestion",
        "credentials_required": False,
        "local_fallback": "No fabricated weather readings; missing live telemetry is explicitly flagged",
        "usage_policy": "Consult mausam.imd.gov.in directly for official cyclone and rainfall warnings.",
    },
]


async def fetch_usgs_regional_earthquakes() -> dict[str, Any]:
    """Fetch recent earthquakes near India/Bay of Bengal from USGS with graceful offline fallback."""
    settings = get_settings()
    if not settings.enable_external_live_feeds:
        return {
            "source": "USGS Earthquake Hazards Program",
            "live_status": "disabled",
            "fallback_used": True,
            "message": "External live feeds disabled by configuration.",
            "events": [],
        }
    try:
        async with httpx.AsyncClient(timeout=6.0) as client:
            resp = await client.get(settings.usgs_earthquake_feed_url)
            resp.raise_for_status()
            payload = resp.json()
        events = []
        for feat in payload.get("features", []):
            coords = (feat.get("geometry") or {}).get("coordinates") or []
            props = feat.get("properties") or {}
            if len(coords) < 2:
                continue
            lon, lat = float(coords[0]), float(coords[1])
            # Filter broadly to India & Bay of Bengal region (5N-36N, 68E-98E)
            if 5.0 <= lat <= 36.0 and 68.0 <= lon <= 98.0:
                events.append(
                    {
                        "id": feat.get("id"),
                        "title": props.get("title") or "USGS Seismic Event",
                        "magnitude": props.get("mag"),
                        "place": props.get("place"),
                        "time_ms": props.get("time"),
                        "latitude": round(lat, 5),
                        "longitude": round(lon, 5),
                        "depth_km": round(float(coords[2]), 2) if len(coords) > 2 else None,
                        "url": props.get("url"),
                    }
                )
        return {
            "source": "USGS Earthquake Hazards Program (Live GeoJSON)",
            "attribution": "U.S. Geological Survey (Public Domain)",
            "live_status": "connected",
            "fallback_used": False,
            "count": len(events),
            "events": events[:25],
        }
    except Exception as exc:
        return {
            "source": "USGS Earthquake Hazards Program",
            "live_status": "offline_fallback",
            "fallback_used": True,
            "message": f"Live USGS feed unreachable ({exc.__class__.__name__}); using local database only.",
            "count": 0,
            "events": [],
        }
