"""Idempotent database seeder for Andhra Pradesh Krishna-Godavari demonstration data."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import SAMPLE_DATA_DIR
from app.models.models import AuditLog, District, EmergencyResource, Incident, User
from app.schemas.schemas import SEVERITY_SCORE_MAP
from app.services.risk_service import get_active_risk_rule, recalculate_all_risks


def seed_database(db: Session, force: bool = False) -> dict[str, int]:
    """Populate districts, default risk rules, synthetic demo incidents, and demo resources."""
    counts = {"districts": 0, "incidents": 0, "resources": 0}

    # 1. Seed default academic user
    if not db.query(User).filter(User.username == "vthoshish").first():
        db.add(
            User(
                username="vthoshish",
                full_name="V. Thoshish Krishna",
                role="Commander",
                email="258p1a05g4@aditya.edu.in",
                is_active=True,
            )
        )
        db.commit()

    # 2. Seed Krishna-Godavari Districts from GeoJSON
    district_file = SAMPLE_DATA_DIR / "krishna_godavari_districts.geojson"
    if district_file.exists() and (force or db.query(District).count() == 0):
        geojson = json.loads(district_file.read_text(encoding="utf-8"))
        for feat in geojson.get("features", []):
            props = feat["properties"]
            existing = db.query(District).filter(District.code == props["code"]).first()
            if existing:
                continue
            d = District(
                code=props["code"],
                name=props["name"],
                official_name=props.get("official_name"),
                state=props.get("state", "Andhra Pradesh"),
                region=props.get("region", "Krishna-Godavari Basin"),
                centroid_lat=float(props["centroid_lat"]),
                centroid_lon=float(props["centroid_lon"]),
                area_sq_km=float(props.get("area_sq_km", 0.0)),
                population=int(props.get("population", 0)),
                elevation_m=float(props.get("elevation_m", 15.0)),
                coastal_exposure=float(props.get("coastal_exposure", 0.5)),
                river_basin_exposure=float(props.get("river_basin_exposure", 0.5)),
                baseline_exposure_index=float(props.get("baseline_exposure_index", 50.0)),
                geojson_geometry=json.dumps(feat["geometry"]),
                boundary_source=props.get("boundary_source", "Natural Earth / geoBoundaries Reference"),
                is_demo_data=True,
            )
            db.add(d)
            counts["districts"] += 1
        db.commit()

    districts_map = {d.name.lower(): d for d in db.query(District).all()}

    # 3. Seed Default Explainable Risk Rule
    get_active_risk_rule(db)

    # 4. Seed Synthetic Demonstration Incidents
    inc_file = SAMPLE_DATA_DIR / "sample_incidents.csv"
    if inc_file.exists() and (force or db.query(Incident).count() == 0):
        with inc_file.open("r", encoding="utf-8") as fh:
            reader = csv.DictReader(fh)
            for idx, row in enumerate(reader, start=1):
                code = f"GS-DEMO-{idx:04d}"
                if db.query(Incident).filter(Incident.incident_code == code).first():
                    continue
                d_name = row["district"].strip()
                d_obj = districts_map.get(d_name.lower())
                lat = float(row["latitude"])
                lon = float(row["longitude"])
                sev = row["severity"].strip()
                occ_dt = datetime.fromisoformat(row["occurred_at"].replace("Z", "+00:00"))
                inc = Incident(
                    incident_code=code,
                    name=row["name"].strip(),
                    category=row["category"].strip(),
                    latitude=lat,
                    longitude=lon,
                    district_id=d_obj.id if d_obj else None,
                    district_name=d_obj.name if d_obj else d_name,
                    occurred_at=occ_dt,
                    severity=sev,
                    severity_score=SEVERITY_SCORE_MAP.get(sev, 2),
                    status=row["status"].strip(),
                    description=row["description"].strip(),
                    data_source=row["data_source"].strip(),
                    affected_population=int(row.get("affected_population", 0) or 0),
                    is_demo_data=True,
                    geom_wkt=f"POINT({lon} {lat})",
                )
                db.add(inc)
                counts["incidents"] += 1
        db.commit()

    # 5. Seed Synthetic Demonstration Emergency Resources
    res_file = SAMPLE_DATA_DIR / "sample_resources.json"
    if res_file.exists() and (force or db.query(EmergencyResource).count() == 0):
        res_items = json.loads(res_file.read_text(encoding="utf-8"))
        for idx, item in enumerate(res_items, start=1):
            code = f"GS-RES-{idx:04d}"
            if db.query(EmergencyResource).filter(EmergencyResource.resource_code == code).first():
                continue
            d_name = item["district"].strip()
            d_obj = districts_map.get(d_name.lower())
            lat = float(item["latitude"])
            lon = float(item["longitude"])
            res = EmergencyResource(
                resource_code=code,
                name=item["name"],
                category=item["category"],
                latitude=lat,
                longitude=lon,
                district_id=d_obj.id if d_obj else None,
                district_name=d_obj.name if d_obj else d_name,
                capacity=int(item.get("capacity", 100)),
                available_capacity=int(item.get("available_capacity", 50)),
                status=item.get("status", "Operational"),
                contact_info=item.get("contact_info", "DEMO-ONLY"),
                address=item.get("address", ""),
                notes=item.get("notes", ""),
                data_source="DEMO DATA (Synthetic Academic Demonstration Facility)",
                is_demo_data=True,
                geom_wkt=f"POINT({lon} {lat})",
            )
            db.add(res)
            counts["resources"] += 1
        db.commit()

    # 6. Compute initial explainable district risk scores
    if counts["districts"] > 0 or counts["incidents"] > 0:
        recalculate_all_risks(db)
        db.add(
            AuditLog(
                action="SEED_DEMO_DATA",
                entity_type="System",
                entity_id="bootstrap",
                actor="System",
                details=json.dumps(counts),
                created_at=datetime.now(timezone.utc),
            )
        )
        db.commit()

    return counts
