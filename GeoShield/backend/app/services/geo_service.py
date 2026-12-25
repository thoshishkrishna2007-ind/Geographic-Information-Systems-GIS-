"""Geospatial processing utilities using Shapely, GeoPandas, Folium, and Pandas."""

from __future__ import annotations

import json
import math
import tempfile
import zipfile
from pathlib import Path
from typing import Any, Optional

import folium
from folium.plugins import HeatMap
import geopandas as gpd
import pandas as pd
from shapely.geometry import Point, shape
from sqlalchemy.orm import Session

from app.models.models import District, Incident

LAT_CANDIDATES = {"latitude", "lat", "y", "lat_deg", "coord_y"}
LON_CANDIDATES = {"longitude", "lon", "lng", "long", "x", "lon_deg", "coord_x"}
NAME_CANDIDATES = {"name", "title", "incident_name", "event", "label", "facility_name"}
CAT_CANDIDATES = {"category", "type", "hazard", "disaster_type", "incident_type"}
DIST_CANDIDATES = {"district", "district_name", "region", "area", "mandal", "adm2"}
SEV_CANDIDATES = {"severity", "level", "priority", "risk"}
STATUS_CANDIDATES = {"status", "state"}
DATE_CANDIDATES = {"occurred_at", "date", "timestamp", "datetime", "event_date", "time"}
DESC_CANDIDATES = {"description", "details", "notes", "summary", "remarks"}
POP_CANDIDATES = {"affected_population", "population", "affected", "impacted"}

VALID_CATEGORIES = {"Flood", "Cyclone", "Landslide", "Drought", "Earthquake", "Fire", "Other"}
VALID_SEVERITIES = {"Low", "Moderate", "High", "Critical"}
VALID_STATUSES = {"Active", "Monitoring", "Contained", "Resolved"}


def validate_coordinates(lat: Any, lon: Any) -> tuple[bool, Optional[float], Optional[float], Optional[str]]:
    """Validate geographic latitude and longitude bounds."""
    try:
        lat_f = float(lat)
        lon_f = float(lon)
    except (TypeError, ValueError):
        return False, None, None, "Non-numeric latitude or longitude"

    if math.isnan(lat_f) or math.isnan(lon_f) or math.isinf(lat_f) or math.isinf(lon_f):
        return False, None, None, "Coordinate contains NaN or infinite value"
    if not (-90.0 <= lat_f <= 90.0):
        return False, None, None, f"Latitude {lat_f} out of range [-90, 90]"
    if not (-180.0 <= lon_f <= 180.0):
        return False, None, None, f"Longitude {lon_f} out of range [-180, 180]"
    return True, round(lat_f, 6), round(lon_f, 6), None


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Compute great-circle distance in kilometers between two WGS84 coordinates."""
    r = 6371.0088
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.atan2(math.sqrt(a), math.sqrt(1 - a))


def match_district_for_point(
    db: Session,
    lat: float,
    lon: float,
    preferred_name: Optional[str] = None,
) -> tuple[Optional[District], str]:
    """Match a WGS84 point to a District via Shapely point-in-polygon, name, or nearest centroid."""
    districts = db.query(District).all()
    if not districts:
        return None, preferred_name or "Unassigned"

    # 1. Exact name match if explicitly provided
    if preferred_name:
        pref_lower = preferred_name.strip().lower()
        for d in districts:
            if d.name.lower() == pref_lower or d.code.lower() == pref_lower:
                return d, d.name

    # 2. Shapely point-in-polygon check
    pt = Point(lon, lat)
    for d in districts:
        try:
            geom_obj = shape(json.loads(d.geojson_geometry))
            if geom_obj.is_valid and (geom_obj.contains(pt) or geom_obj.touches(pt)):
                return d, d.name
        except Exception:
            continue

    # 3. Nearest district within 80 km fallback (useful for coastal points near Krishna-Godavari)
    nearest = min(districts, key=lambda d: haversine_km(lat, lon, d.centroid_lat, d.centroid_lon))
    dist_km = haversine_km(lat, lon, nearest.centroid_lat, nearest.centroid_lon)
    if dist_km <= 80.0:
        return nearest, preferred_name or nearest.name

    return None, preferred_name or "Outside Demonstration Region"


def detect_field_mapping(columns: list[str]) -> dict[str, Optional[str]]:
    """Auto-detect standard GeoShield columns from arbitrary uploaded tabular/GeoJSON fields."""
    lower_map = {c.lower().strip(): c for c in columns}

    def pick(candidates: set[str]) -> Optional[str]:
        for cand in candidates:
            if cand in lower_map:
                return lower_map[cand]
        for lc, orig in lower_map.items():
            for cand in candidates:
                if cand in lc:
                    return orig
        return None

    return {
        "name": pick(NAME_CANDIDATES),
        "category": pick(CAT_CANDIDATES),
        "latitude": pick(LAT_CANDIDATES),
        "longitude": pick(LON_CANDIDATES),
        "district_name": pick(DIST_CANDIDATES),
        "severity": pick(SEV_CANDIDATES),
        "status": pick(STATUS_CANDIDATES),
        "occurred_at": pick(DATE_CANDIDATES),
        "description": pick(DESC_CANDIDATES),
        "affected_population": pick(POP_CANDIDATES),
    }


def normalize_category(val: Any, default: str = "Other") -> str:
    if not val:
        return default
    s = str(val).strip().lower()
    for valid in VALID_CATEGORIES:
        if valid.lower() == s or valid.lower() in s:
            return valid
    return default


def normalize_severity(val: Any, default: str = "Moderate") -> str:
    if not val:
        return default
    s = str(val).strip().lower()
    mapping = {
        "1": "Low",
        "2": "Moderate",
        "3": "High",
        "4": "Critical",
        "low": "Low",
        "minor": "Low",
        "moderate": "Moderate",
        "medium": "Moderate",
        "high": "High",
        "severe": "High",
        "critical": "Critical",
        "extreme": "Critical",
    }
    return mapping.get(s, default)


def normalize_status(val: Any, default: str = "Active") -> str:
    if not val:
        return default
    s = str(val).strip().lower()
    for valid in VALID_STATUSES:
        if valid.lower() == s:
            return valid
    return default


def parse_uploaded_file(file_path: Path, ext: str) -> dict[str, Any]:
    """Parse CSV, GeoJSON, JSON, or Shapefile ZIP into normalized preview records & diagnostics."""
    ext = ext.lower()
    errors: list[dict[str, Any]] = []
    warnings: list[str] = []
    records: list[dict[str, Any]] = []
    columns: list[str] = []
    file_format = ext.lstrip(".").upper()

    if ext == ".csv":
        file_format = "CSV"
        try:
            df = pd.read_csv(file_path)
        except Exception as exc:
            raise ValueError(f"Failed to parse CSV file: {exc}") from exc
        if df.empty:
            raise ValueError("Uploaded CSV file contains no data rows.")
        columns = [str(c) for c in df.columns.tolist()]
        df = df.where(pd.notnull(df), None)
        records = df.to_dict(orient="records")

    elif ext in {".geojson", ".json"}:
        try:
            raw_text = file_path.read_text(encoding="utf-8")
            payload = json.loads(raw_text)
        except Exception as exc:
            raise ValueError(f"Invalid JSON/GeoJSON syntax: {exc}") from exc

        if isinstance(payload, dict) and payload.get("type") == "FeatureCollection":
            file_format = "GeoJSON"
            features = payload.get("features")
            if not isinstance(features, list):
                raise ValueError("Invalid GeoJSON: 'features' must be a list.")
            if not features:
                raise ValueError("GeoJSON FeatureCollection contains 0 features.")
            col_set: set[str] = {"latitude", "longitude"}
            for idx, feat in enumerate(features, start=1):
                if not isinstance(feat, dict) or feat.get("type") != "Feature":
                    errors.append({"row": idx, "message": "Invalid GeoJSON Feature object."})
                    continue
                geom = feat.get("geometry")
                props = feat.get("properties") or {}
                if not isinstance(geom, dict) or not geom.get("type"):
                    errors.append({"row": idx, "message": "Feature missing valid geometry object."})
                    continue
                try:
                    shp = shape(geom)
                    if shp.is_empty or not shp.is_valid:
                        errors.append({"row": idx, "message": "Invalid or empty GeoJSON geometry."})
                        continue
                    centroid = shp.centroid if shp.geom_type != "Point" else shp
                    lon, lat = centroid.x, centroid.y
                    if shp.geom_type != "Point":
                        warnings.append(
                            f"Row {idx}: {shp.geom_type} geometry represented using centroid ({lat:.4f}, {lon:.4f})."
                        )
                except Exception as exc:
                    errors.append({"row": idx, "message": f"Geometry error: {exc}"})
                    continue
                row = dict(props)
                row["latitude"] = round(float(lat), 6)
                row["longitude"] = round(float(lon), 6)
                row["_geometry_type"] = geom.get("type")
                col_set.update(row.keys())
                records.append(row)
            columns = sorted([c for c in col_set if not c.startswith("_")])

        elif isinstance(payload, list):
            file_format = "JSON"
            if not payload:
                raise ValueError("JSON array contains no records.")
            if not all(isinstance(item, dict) for item in payload):
                raise ValueError("JSON array must contain object records.")
            records = payload
            col_set = set()
            for r in records:
                col_set.update(r.keys())
            columns = sorted(col_set)
        else:
            raise ValueError(
                "Unsupported JSON structure. Expected GeoJSON FeatureCollection or JSON array of objects."
            )

    elif ext == ".zip":
        file_format = "Shapefile ZIP"
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                with zipfile.ZipFile(file_path, "r") as zf:
                    # Zip-slip path traversal check
                    for member in zf.namelist():
                        member_path = Path(tmpdir) / member
                        if not str(member_path.resolve()).startswith(str(Path(tmpdir).resolve())):
                            raise ValueError("Unsafe path detected inside ZIP archive.")
                    zf.extractall(tmpdir)
                shp_files = list(Path(tmpdir).rglob("*.shp"))
                if not shp_files:
                    raise ValueError("ZIP archive does not contain a .shp shapefile.")
                gdf = gpd.read_file(shp_files[0])
                if gdf.crs is not None and gdf.crs.to_epsg() != 4326:
                    gdf = gdf.to_crs(epsg=4326)
                for idx, row_s in gdf.iterrows():
                    geom = row_s.geometry
                    if geom is None or geom.is_empty:
                        errors.append({"row": int(idx) + 1, "message": "Missing shapefile geometry."})
                        continue
                    pt = geom.centroid if geom.geom_type != "Point" else geom
                    rec = {k: (None if pd.isna(v) else v) for k, v in row_s.drop("geometry").items()}
                    rec["latitude"] = round(float(pt.y), 6)
                    rec["longitude"] = round(float(pt.x), 6)
                    records.append(rec)
                columns = [c for c in gdf.columns if c != "geometry"] + ["latitude", "longitude"]
        except ValueError:
            raise
        except Exception as exc:
            raise ValueError(f"Failed to read Shapefile ZIP: {exc}") from exc
    else:
        raise ValueError(f"Unsupported file format: {ext}")

    mapping = detect_field_mapping(columns)
    lat_col = mapping.get("latitude")
    lon_col = mapping.get("longitude")

    valid_count = 0
    missing_fields: dict[str, int] = {}
    if not lat_col or not lon_col:
        warnings.append(
            "Geographic latitude/longitude columns could not be auto-detected; please map them before confirming."
        )
    else:
        for idx, rec in enumerate(records, start=1):
            ok, _, _, err_msg = validate_coordinates(rec.get(lat_col), rec.get(lon_col))
            if ok:
                valid_count += 1
            else:
                errors.append({"row": idx, "message": err_msg or "Invalid coordinates"})
            for key in ("name", "category", "district_name"):
                col = mapping.get(key)
                if not col or rec.get(col) in (None, ""):
                    missing_fields[key] = missing_fields.get(key, 0) + 1

    if missing_fields:
        for field_name, cnt in missing_fields.items():
            warnings.append(f"{cnt} record(s) missing '{field_name}' — defaults or spatial matching will apply.")

    return {
        "file_format": file_format,
        "columns": columns,
        "detected_mapping": mapping,
        "total_rows": len(records) + (len([e for e in errors if "Feature" in e["message"] or "geometry" in e["message"].lower()]) if file_format == "GeoJSON" else 0),
        "parsed_rows": len(records),
        "valid_coordinate_rows": valid_count,
        "errors": errors[:50],
        "error_count": len(errors),
        "warnings": warnings[:25],
        "preview": records[:15],
        "all_records": records,
    }


def generate_folium_map_html(db: Session) -> str:
    """Generate a standalone interactive Folium HTML map with boundaries, incidents, and heatmap."""
    m = folium.Map(location=[16.62, 81.25], zoom_start=8, tiles="OpenStreetMap")

    districts = db.query(District).all()
    for d in districts:
        try:
            geom = json.loads(d.geojson_geometry)
            folium.GeoJson(
                {"type": "Feature", "properties": {"name": d.name, "code": d.code}, "geometry": geom},
                name=d.name,
                style_function=lambda _x: {
                    "color": "#22d3ee",
                    "weight": 1.8,
                    "fillColor": "#0891b2",
                    "fillOpacity": 0.12,
                },
                tooltip=f"{d.name} ({d.code})",
            ).add_to(m)
        except Exception:
            continue

    incidents = db.query(Incident).all()
    heat_data = []
    sev_colors = {"Low": "#38bdf8", "Moderate": "#f59e0b", "High": "#f97316", "Critical": "#ef4444"}
    for inc in incidents:
        color = sev_colors.get(inc.severity, "#22d3ee")
        folium.CircleMarker(
            location=[inc.latitude, inc.longitude],
            radius=6 + inc.severity_score,
            color=color,
            fill=True,
            fill_opacity=0.8,
            popup=f"<b>{inc.name}</b><br>{inc.category} | {inc.severity}<br>{inc.district_name}",
        ).add_to(m)
        heat_data.append([inc.latitude, inc.longitude, inc.severity_score / 4.0])

    if heat_data:
        HeatMap(heat_data, radius=24, blur=18, name="Incident Intensity Heatmap").add_to(m)

    folium.LayerControl().add_to(m)
    return m._repr_html_()
