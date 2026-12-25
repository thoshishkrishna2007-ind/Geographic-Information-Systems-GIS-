"""Complete FastAPI REST endpoints for GeoShield."""

from __future__ import annotations

import json
import math
import uuid
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import HTMLResponse, Response
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.config import IMPORTED_DATA_DIR, get_settings
from app.core.database import get_db
from app.core.security import sanitize_filename, sanitize_text, verify_api_key
from app.models.models import (
    AuditLog,
    Dataset,
    District,
    EmergencyResource,
    Incident,
)
from app.schemas.schemas import (
    SEVERITY_SCORE_MAP,
    DatasetConfirmRequest,
    DatasetOut,
    IncidentCreate,
    IncidentOut,
    IncidentUpdate,
    PaginatedIncidents,
    PaginatedResources,
    ResourceCreate,
    ResourceOut,
    ResourceUpdate,
    RiskRuleOut,
    RiskRuleUpdate,
)
from app.services.external_data_service import (
    OPEN_DATA_SOURCES,
    fetch_usgs_regional_earthquakes,
)
from app.services.geo_service import (
    generate_folium_map_html,
    match_district_for_point,
    normalize_category,
    normalize_severity,
    normalize_status,
    parse_uploaded_file,
    validate_coordinates,
)
from app.services.hotspot_service import run_dbscan_hotspot_analysis
from app.services.report_service import (
    generate_csv_export,
    generate_excel_export,
    generate_pdf_report,
)
from app.services.risk_service import (
    RISK_DISCLAIMER,
    get_active_risk_rule,
    get_latest_risk_assessments,
    recalculate_all_risks,
)
from app.services.seed_service import seed_database

router = APIRouter(prefix="/api/v1")


def _log_audit(
    db: Session,
    action: str,
    entity_type: str,
    entity_id: Optional[str] = None,
    actor: str = "GIS Operator",
    details: Optional[dict[str, Any]] = None,
) -> None:
    db.add(
        AuditLog(
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            actor=actor,
            details=json.dumps(details or {}),
            created_at=datetime.now(timezone.utc),
        )
    )


# ---------------------------------------------------------------------------
# 1. Health & System Status
# ---------------------------------------------------------------------------
@router.get("/health", tags=["System"])
def health_check(db: Session = Depends(get_db)) -> dict[str, Any]:
    settings = get_settings()
    return {
        "status": "healthy",
        "application": settings.app_name,
        "version": settings.app_version,
        "database_dialect": "postgresql+postgis" if settings.is_postgres else "sqlite",
        "counts": {
            "districts": db.query(District).count(),
            "incidents": db.query(Incident).count(),
            "resources": db.query(EmergencyResource).count(),
            "datasets": db.query(Dataset).count(),
        },
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
    }


# ---------------------------------------------------------------------------
# 2. Overview Dashboard Summary (100% Database-Driven)
# ---------------------------------------------------------------------------
@router.get("/dashboard/summary", tags=["Dashboard"])
def dashboard_summary(db: Session = Depends(get_db)) -> dict[str, Any]:
    incidents = db.query(Incident).order_by(Incident.occurred_at.desc()).all()
    resources = db.query(EmergencyResource).all()
    districts = db.query(District).order_by(District.name.asc()).all()
    risks = get_latest_risk_assessments(db)
    hotspots = run_dbscan_hotspot_analysis(db)

    total_incidents = len(incidents)
    active_incidents = sum(1 for i in incidents if i.status in {"Active", "Monitoring"})
    critical_locations = sum(1 for i in incidents if i.severity == "Critical")
    high_risk_districts = sum(1 for r in risks if r["risk_level"] in {"High", "Critical"})
    demo_incident_count = sum(1 for i in incidents if i.is_demo_data)
    demo_resource_count = sum(1 for r in resources if r.is_demo_data)

    cat_counter = Counter(i.category for i in incidents)
    category_distribution = [
        {"category": k, "count": v}
        for k, v in sorted(cat_counter.items(), key=lambda x: x[1], reverse=True)
    ]

    risk_counter = Counter(r["risk_level"] for r in risks)
    risk_distribution = [
        {"level": lvl, "count": risk_counter.get(lvl, 0)}
        for lvl in ("Critical", "High", "Moderate", "Low")
    ]

    risk_by_dist = {r["district_id"]: r for r in risks}
    district_stats = []
    for d in districts:
        d_inc = [i for i in incidents if i.district_id == d.id]
        d_res = [r for r in resources if r.district_id == d.id]
        r_info = risk_by_dist.get(d.id, {})
        district_stats.append(
            {
                "id": d.id,
                "code": d.code,
                "name": d.name,
                "incident_count": len(d_inc),
                "active_incidents": sum(1 for i in d_inc if i.status in {"Active", "Monitoring"}),
                "critical_incidents": sum(1 for i in d_inc if i.severity == "Critical"),
                "resource_count": len(d_res),
                "risk_score": r_info.get("risk_score", 0.0),
                "risk_level": r_info.get("risk_level", "Low"),
                "centroid_lat": d.centroid_lat,
                "centroid_lon": d.centroid_lon,
            }
        )
    district_stats.sort(key=lambda x: x["risk_score"], reverse=True)

    recent_activity = [IncidentOut.model_validate(i).model_dump() for i in incidents[:8]]

    return {
        "kpis": {
            "total_incidents": total_incidents,
            "active_incidents": active_incidents,
            "critical_risk_locations": critical_locations,
            "high_risk_districts": high_risk_districts,
            "emergency_resources": len(resources),
            "hotspot_clusters": hotspots["cluster_count"],
            "total_affected_population": sum(i.affected_population for i in incidents),
        },
        "demo_data_notice": {
            "contains_demo_data": demo_incident_count > 0 or demo_resource_count > 0,
            "demo_incident_count": demo_incident_count,
            "demo_resource_count": demo_resource_count,
            "label": "DEMO DATA — Synthetic Andhra Pradesh (Krishna-Godavari) academic sample records are clearly tagged.",
        },
        "category_distribution": category_distribution,
        "risk_distribution": risk_distribution,
        "district_statistics": district_stats,
        "hotspot_summary": {
            "cluster_count": hotspots["cluster_count"],
            "noise_points": hotspots["noise_points"],
            "top_clusters": hotspots["clusters"][:4],
            "disclaimer": hotspots["disclaimer"],
        },
        "recent_activity": recent_activity,
        "generated_at": datetime.now(timezone.utc).isoformat(),
    }


# ---------------------------------------------------------------------------
# 3. Districts & Boundaries
# ---------------------------------------------------------------------------
@router.get("/districts", tags=["Districts"])
def list_districts(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    districts = db.query(District).order_by(District.name.asc()).all()
    incidents = db.query(Incident).all()
    resources = db.query(EmergencyResource).all()
    risks = {r["district_id"]: r for r in get_latest_risk_assessments(db)}

    out = []
    for d in districts:
        d_inc = [i for i in incidents if i.district_id == d.id]
        d_res = [r for r in resources if r.district_id == d.id]
        r_info = risks.get(d.id, {})
        out.append(
            {
                "id": d.id,
                "code": d.code,
                "name": d.name,
                "official_name": d.official_name,
                "state": d.state,
                "region": d.region,
                "centroid_lat": d.centroid_lat,
                "centroid_lon": d.centroid_lon,
                "area_sq_km": d.area_sq_km,
                "population": d.population,
                "elevation_m": d.elevation_m,
                "coastal_exposure": d.coastal_exposure,
                "river_basin_exposure": d.river_basin_exposure,
                "baseline_exposure_index": d.baseline_exposure_index,
                "boundary_source": d.boundary_source,
                "is_demo_data": d.is_demo_data,
                "incident_count": len(d_inc),
                "active_incident_count": sum(1 for i in d_inc if i.status in {"Active", "Monitoring"}),
                "resource_count": len(d_res),
                "latest_risk_score": r_info.get("risk_score", 0.0),
                "latest_risk_level": r_info.get("risk_level", "Low"),
                "geometry": json.loads(d.geojson_geometry),
            }
        )
    return out


@router.get("/districts/geojson", tags=["Districts"])
def districts_geojson(db: Session = Depends(get_db)) -> dict[str, Any]:
    items = list_districts(db)
    features = []
    for d in items:
        geom = d.pop("geometry")
        features.append({"type": "Feature", "properties": d, "geometry": geom})
    return {"type": "FeatureCollection", "features": features}


# ---------------------------------------------------------------------------
# 4. Incident Management CRUD + Spatial & Attribute Filtering
# ---------------------------------------------------------------------------
@router.get("/incidents", response_model=PaginatedIncidents, tags=["Incidents"])
def list_incidents(
    search: Optional[str] = None,
    category: Optional[str] = None,
    severity: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    district: Optional[str] = None,
    min_lat: Optional[float] = Query(default=None, ge=-90.0, le=90.0),
    max_lat: Optional[float] = Query(default=None, ge=-90.0, le=90.0),
    min_lon: Optional[float] = Query(default=None, ge=-180.0, le=180.0),
    max_lon: Optional[float] = Query(default=None, ge=-180.0, le=180.0),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=500),
    db: Session = Depends(get_db),
) -> PaginatedIncidents:
    q = db.query(Incident)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            or_(
                Incident.name.ilike(term),
                Incident.incident_code.ilike(term),
                Incident.description.ilike(term),
                Incident.district_name.ilike(term),
                Incident.data_source.ilike(term),
            )
        )
    if category and category != "All":
        q = q.filter(Incident.category == category)
    if severity and severity != "All":
        q = q.filter(Incident.severity == severity)
    if status_filter and status_filter != "All":
        q = q.filter(Incident.status == status_filter)
    if district and district != "All":
        q = q.filter(Incident.district_name == district)
    if min_lat is not None:
        q = q.filter(Incident.latitude >= min_lat)
    if max_lat is not None:
        q = q.filter(Incident.latitude <= max_lat)
    if min_lon is not None:
        q = q.filter(Incident.longitude >= min_lon)
    if max_lon is not None:
        q = q.filter(Incident.longitude <= max_lon)

    total = q.count()
    items = (
        q.order_by(Incident.occurred_at.desc(), Incident.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    total_pages = max(1, math.ceil(total / page_size))
    return PaginatedIncidents(
        items=[IncidentOut.model_validate(i) for i in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/incidents/{incident_id}", response_model=IncidentOut, tags=["Incidents"])
def get_incident(incident_id: int, db: Session = Depends(get_db)) -> IncidentOut:
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found.")
    return IncidentOut.model_validate(inc)


@router.post(
    "/incidents",
    response_model=IncidentOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_api_key)],
    tags=["Incidents"],
)
def create_incident(payload: IncidentCreate, db: Session = Depends(get_db)) -> IncidentOut:
    dist_obj, resolved_dist_name = match_district_for_point(
        db, payload.latitude, payload.longitude, payload.district_name
    )
    code = f"GS-INC-{datetime.now(timezone.utc).strftime('%Y%m')}-{uuid.uuid4().hex[:5].upper()}"
    inc = Incident(
        incident_code=code,
        name=sanitize_text(payload.name, 220) or payload.name,
        category=payload.category,
        latitude=payload.latitude,
        longitude=payload.longitude,
        district_id=dist_obj.id if dist_obj else None,
        district_name=resolved_dist_name,
        occurred_at=payload.occurred_at or datetime.now(timezone.utc),
        severity=payload.severity,
        severity_score=SEVERITY_SCORE_MAP[payload.severity],
        status=payload.status,
        description=sanitize_text(payload.description, 2000) or "",
        data_source=sanitize_text(payload.data_source, 200) or "Manual Entry",
        affected_population=payload.affected_population,
        is_demo_data=payload.is_demo_data,
        geom_wkt=f"POINT({payload.longitude} {payload.latitude})",
    )
    db.add(inc)
    db.commit()
    db.refresh(inc)
    _log_audit(db, "CREATE_INCIDENT", "Incident", str(inc.id), details={"code": inc.incident_code, "district": inc.district_name})
    recalculate_all_risks(db)
    return IncidentOut.model_validate(inc)


@router.put(
    "/incidents/{incident_id}",
    response_model=IncidentOut,
    dependencies=[Depends(verify_api_key)],
    tags=["Incidents"],
)
def update_incident(
    incident_id: int, payload: IncidentUpdate, db: Session = Depends(get_db)
) -> IncidentOut:
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found.")

    updates = payload.model_dump(exclude_unset=True)
    for field, val in updates.items():
        if field in {"name", "description", "data_source"} and isinstance(val, str):
            val = sanitize_text(val)
        setattr(inc, field, val)

    if "severity" in updates and updates["severity"]:
        inc.severity_score = SEVERITY_SCORE_MAP[updates["severity"]]

    if "latitude" in updates or "longitude" in updates or "district_name" in updates:
        dist_obj, resolved_name = match_district_for_point(
            db, inc.latitude, inc.longitude, updates.get("district_name") or inc.district_name
        )
        inc.district_id = dist_obj.id if dist_obj else None
        inc.district_name = resolved_name
        inc.geom_wkt = f"POINT({inc.longitude} {inc.latitude})"

    db.commit()
    db.refresh(inc)
    _log_audit(db, "UPDATE_INCIDENT", "Incident", str(inc.id), details={"fields": list(updates.keys())})
    recalculate_all_risks(db)
    return IncidentOut.model_validate(inc)


@router.delete(
    "/incidents/{incident_id}",
    status_code=status.HTTP_200_OK,
    dependencies=[Depends(verify_api_key)],
    tags=["Incidents"],
)
def delete_incident(incident_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    inc = db.query(Incident).filter(Incident.id == incident_id).first()
    if not inc:
        raise HTTPException(status_code=404, detail="Incident not found.")
    code = inc.incident_code
    db.delete(inc)
    db.commit()
    _log_audit(db, "DELETE_INCIDENT", "Incident", str(incident_id), details={"code": code})
    recalculate_all_risks(db)
    return {"deleted": True, "id": incident_id, "incident_code": code}


# ---------------------------------------------------------------------------
# 5. Emergency Resources Management
# ---------------------------------------------------------------------------
@router.get("/resources", response_model=PaginatedResources, tags=["Emergency Resources"])
def list_resources(
    search: Optional[str] = None,
    category: Optional[str] = None,
    district: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=500),
    db: Session = Depends(get_db),
) -> PaginatedResources:
    q = db.query(EmergencyResource)
    if search:
        term = f"%{search.strip()}%"
        q = q.filter(
            or_(
                EmergencyResource.name.ilike(term),
                EmergencyResource.resource_code.ilike(term),
                EmergencyResource.district_name.ilike(term),
                EmergencyResource.address.ilike(term),
            )
        )
    if category and category != "All":
        q = q.filter(EmergencyResource.category == category)
    if district and district != "All":
        q = q.filter(EmergencyResource.district_name == district)
    if status_filter and status_filter != "All":
        q = q.filter(EmergencyResource.status == status_filter)

    total = q.count()
    items = (
        q.order_by(EmergencyResource.district_name.asc(), EmergencyResource.name.asc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return PaginatedResources(
        items=[ResourceOut.model_validate(r) for r in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, math.ceil(total / page_size)),
    )


@router.post(
    "/resources",
    response_model=ResourceOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_api_key)],
    tags=["Emergency Resources"],
)
def create_resource(payload: ResourceCreate, db: Session = Depends(get_db)) -> ResourceOut:
    dist_obj, resolved_dist = match_district_for_point(
        db, payload.latitude, payload.longitude, payload.district_name
    )
    code = f"GS-RES-{uuid.uuid4().hex[:6].upper()}"
    res = EmergencyResource(
        resource_code=code,
        name=sanitize_text(payload.name, 220) or payload.name,
        category=payload.category,
        latitude=payload.latitude,
        longitude=payload.longitude,
        district_id=dist_obj.id if dist_obj else None,
        district_name=resolved_dist,
        capacity=payload.capacity,
        available_capacity=min(payload.available_capacity, payload.capacity) if payload.capacity > 0 else payload.available_capacity,
        status=payload.status,
        contact_info=sanitize_text(payload.contact_info, 200) or "Not provided",
        address=sanitize_text(payload.address, 300) or "",
        notes=sanitize_text(payload.notes, 1500) or "",
        data_source=sanitize_text(payload.data_source, 200) or "Manual Entry",
        is_demo_data=payload.is_demo_data,
        geom_wkt=f"POINT({payload.longitude} {payload.latitude})",
    )
    db.add(res)
    db.commit()
    db.refresh(res)
    _log_audit(db, "CREATE_RESOURCE", "EmergencyResource", str(res.id), details={"code": res.resource_code})
    db.commit()
    return ResourceOut.model_validate(res)


@router.put(
    "/resources/{resource_id}",
    response_model=ResourceOut,
    dependencies=[Depends(verify_api_key)],
    tags=["Emergency Resources"],
)
def update_resource(
    resource_id: int, payload: ResourceUpdate, db: Session = Depends(get_db)
) -> ResourceOut:
    res = db.query(EmergencyResource).filter(EmergencyResource.id == resource_id).first()
    if not res:
        raise HTTPException(status_code=404, detail="Emergency resource not found.")
    updates = payload.model_dump(exclude_unset=True)
    for k, v in updates.items():
        if isinstance(v, str):
            v = sanitize_text(v)
        setattr(res, k, v)
    if "latitude" in updates or "longitude" in updates or "district_name" in updates:
        dist_obj, resolved_name = match_district_for_point(
            db, res.latitude, res.longitude, updates.get("district_name") or res.district_name
        )
        res.district_id = dist_obj.id if dist_obj else None
        res.district_name = resolved_name
        res.geom_wkt = f"POINT({res.longitude} {res.latitude})"
    db.commit()
    db.refresh(res)
    _log_audit(db, "UPDATE_RESOURCE", "EmergencyResource", str(res.id), details={"fields": list(updates.keys())})
    db.commit()
    return ResourceOut.model_validate(res)


@router.delete(
    "/resources/{resource_id}",
    dependencies=[Depends(verify_api_key)],
    tags=["Emergency Resources"],
)
def delete_resource(resource_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    res = db.query(EmergencyResource).filter(EmergencyResource.id == resource_id).first()
    if not res:
        raise HTTPException(status_code=404, detail="Emergency resource not found.")
    code = res.resource_code
    db.delete(res)
    db.commit()
    _log_audit(db, "DELETE_RESOURCE", "EmergencyResource", str(resource_id), details={"code": code})
    db.commit()
    return {"deleted": True, "id": resource_id, "resource_code": code}


# ---------------------------------------------------------------------------
# 6. Explainable Risk Intelligence Engine
# ---------------------------------------------------------------------------
@router.get("/risk/assessments", tags=["Risk Intelligence"])
def get_risk_assessments(db: Session = Depends(get_db)) -> dict[str, Any]:
    rule = get_active_risk_rule(db)
    assessments = get_latest_risk_assessments(db)
    return {
        "rule": RiskRuleOut.model_validate(rule).model_dump(),
        "assessments": assessments,
        "summary": {
            "total_districts": len(assessments),
            "critical_count": sum(1 for a in assessments if a["risk_level"] == "Critical"),
            "high_count": sum(1 for a in assessments if a["risk_level"] == "High"),
            "moderate_count": sum(1 for a in assessments if a["risk_level"] == "Moderate"),
            "low_count": sum(1 for a in assessments if a["risk_level"] == "Low"),
            "average_score": round(
                sum(a["risk_score"] for a in assessments) / len(assessments), 2
            )
            if assessments
            else 0.0,
        },
        "disclaimer": RISK_DISCLAIMER,
    }


@router.post("/risk/calculate", dependencies=[Depends(verify_api_key)], tags=["Risk Intelligence"])
def calculate_risks(db: Session = Depends(get_db)) -> dict[str, Any]:
    assessments = recalculate_all_risks(db)
    _log_audit(db, "RECALCULATE_RISK", "RiskAssessment", details={"districts_scored": len(assessments)})
    db.commit()
    return get_risk_assessments(db)


@router.get("/risk/rules", response_model=RiskRuleOut, tags=["Risk Intelligence"])
def get_risk_rule(db: Session = Depends(get_db)) -> RiskRuleOut:
    return RiskRuleOut.model_validate(get_active_risk_rule(db))


@router.put("/risk/rules", response_model=RiskRuleOut, dependencies=[Depends(verify_api_key)], tags=["Risk Intelligence"])
def update_risk_rule(payload: RiskRuleUpdate, db: Session = Depends(get_db)) -> RiskRuleOut:
    if not (payload.low_max < payload.moderate_max < payload.high_max <= payload.critical_max):
        raise HTTPException(
            status_code=422,
            detail="Thresholds must strictly increase: low_max < moderate_max < high_max <= critical_max.",
        )
    weight_sum = (
        payload.weight_frequency
        + payload.weight_severity
        + payload.weight_recency
        + payload.weight_exposure
        + payload.weight_environmental
    )
    if weight_sum <= 0:
        raise HTTPException(status_code=422, detail="At least one indicator weight must be positive.")

    rule = get_active_risk_rule(db)
    for field, val in payload.model_dump().items():
        setattr(rule, field, val)
    db.commit()
    db.refresh(rule)
    recalculate_all_risks(db)
    _log_audit(db, "UPDATE_RISK_RULE", "RiskRule", str(rule.id), details=payload.model_dump())
    db.commit()
    return RiskRuleOut.model_validate(rule)


# ---------------------------------------------------------------------------
# 7. Hotspot Analysis (DBSCAN + Density + Time Comparisons)
# ---------------------------------------------------------------------------
@router.get("/hotspots", tags=["Hotspot Analysis"])
def get_hotspots(
    eps_km: float = Query(default=28.0, ge=1.0, le=250.0),
    min_samples: int = Query(default=2, ge=2, le=20),
    category: Optional[str] = None,
    district: Optional[str] = None,
    days_window: Optional[int] = Query(default=None, ge=1, le=3650),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return run_dbscan_hotspot_analysis(
        db=db,
        eps_km=eps_km,
        min_samples=min_samples,
        category=category,
        district_name=district,
        days_window=days_window,
    )


# ---------------------------------------------------------------------------
# 8. Geographic Data Import (Upload -> Preview/Validate -> Confirm -> History)
# ---------------------------------------------------------------------------
@router.post("/datasets/upload", dependencies=[Depends(verify_api_key)], tags=["Geographic Data Import"])
async def upload_dataset(
    file: UploadFile = File(...),
    target_type: str = Query(default="incidents"),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    settings = get_settings()
    orig_name = sanitize_filename(file.filename or "dataset.csv")
    ext = Path(orig_name).suffix.lower()

    if ext not in settings.allowed_extensions_set:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file extension '{ext}'. Allowed formats: {', '.join(sorted(settings.allowed_extensions_set))}",
        )

    content = await file.read()
    if len(content) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File exceeds maximum allowed limit of {settings.max_upload_size_mb} MB.",
        )

    stored_name = f"{datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')}_{uuid.uuid4().hex[:6]}_{orig_name}"
    stored_path = IMPORTED_DATA_DIR / stored_name
    stored_path.write_bytes(content)

    try:
        parsed = parse_uploaded_file(stored_path, ext)
    except ValueError as exc:
        stored_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    ds = Dataset(
        filename=orig_name,
        stored_path=str(stored_path),
        file_format=parsed["file_format"],
        target_type=target_type,
        file_size_bytes=len(content),
        total_rows=parsed["parsed_rows"],
        imported_rows=0,
        error_rows=parsed["error_count"],
        warning_count=len(parsed["warnings"]),
        field_mapping=json.dumps(parsed["detected_mapping"]),
        validation_summary=json.dumps(
            {
                "valid_coordinate_rows": parsed["valid_coordinate_rows"],
                "errors": parsed["errors"],
                "warnings": parsed["warnings"],
                "columns": parsed["columns"],
            }
        ),
        status="Previewed",
        uploaded_by="GIS Operator",
    )
    db.add(ds)
    db.commit()
    db.refresh(ds)

    return {
        "dataset_id": ds.id,
        "filename": ds.filename,
        "file_format": ds.file_format,
        "file_size_bytes": ds.file_size_bytes,
        "columns": parsed["columns"],
        "detected_mapping": parsed["detected_mapping"],
        "total_rows": parsed["parsed_rows"],
        "valid_coordinate_rows": parsed["valid_coordinate_rows"],
        "error_count": parsed["error_count"],
        "errors": parsed["errors"],
        "warnings": parsed["warnings"],
        "preview": parsed["preview"],
    }


@router.post("/datasets/{dataset_id}/confirm", dependencies=[Depends(verify_api_key)], tags=["Geographic Data Import"])
def confirm_dataset_import(
    dataset_id: int,
    payload: DatasetConfirmRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    ds = db.query(Dataset).filter(Dataset.id == dataset_id).first()
    if not ds:
        raise HTTPException(status_code=404, detail="Dataset upload record not found.")

    stored_path = Path(ds.stored_path)
    if not stored_path.exists():
        raise HTTPException(status_code=404, detail="Uploaded dataset file is no longer available on disk.")

    ext = stored_path.suffix.lower()
    parsed = parse_uploaded_file(stored_path, ext)
    mapping = payload.field_mapping or parsed["detected_mapping"]

    lat_col = mapping.get("latitude")
    lon_col = mapping.get("longitude")
    if not lat_col or not lon_col:
        raise HTTPException(
            status_code=422, detail="Both 'latitude' and 'longitude' columns must be mapped before import."
        )

    imported_count = 0
    import_errors: list[dict[str, Any]] = []

    for idx, rec in enumerate(parsed["all_records"], start=1):
        ok, lat, lon, err = validate_coordinates(rec.get(lat_col), rec.get(lon_col))
        if not ok or lat is None or lon is None:
            import_errors.append({"row": idx, "message": err or "Invalid coordinate"})
            continue

        raw_name = rec.get(mapping.get("name") or "") if mapping.get("name") else None
        inc_name = sanitize_text(str(raw_name), 220) if raw_name else f"Imported Record #{idx} ({ds.filename})"
        category = normalize_category(
            rec.get(mapping.get("category") or "") if mapping.get("category") else None,
            default=payload.default_category,
        )
        severity = normalize_severity(
            rec.get(mapping.get("severity") or "") if mapping.get("severity") else None,
            default=payload.default_severity,
        )
        inc_status = normalize_status(
            rec.get(mapping.get("status") or "") if mapping.get("status") else None,
            default=payload.default_status,
        )
        pref_district = (
            str(rec.get(mapping.get("district_name") or "")).strip()
            if mapping.get("district_name") and rec.get(mapping.get("district_name") or "")
            else None
        )
        dist_obj, resolved_dist = match_district_for_point(db, lat, lon, pref_district)

        raw_date = rec.get(mapping.get("occurred_at") or "") if mapping.get("occurred_at") else None
        occ_dt = datetime.now(timezone.utc)
        if raw_date:
            try:
                occ_dt = datetime.fromisoformat(str(raw_date).replace("Z", "+00:00"))
            except ValueError:
                pass

        raw_desc = rec.get(mapping.get("description") or "") if mapping.get("description") else ""
        raw_pop = rec.get(mapping.get("affected_population") or "") if mapping.get("affected_population") else 0
        try:
            aff_pop = max(0, int(float(raw_pop or 0)))
        except (TypeError, ValueError):
            aff_pop = 0

        code = f"GS-IMP-{ds.id}-{idx:03d}-{uuid.uuid4().hex[:4].upper()}"
        inc = Incident(
            incident_code=code,
            name=inc_name,
            category=category,
            latitude=lat,
            longitude=lon,
            district_id=dist_obj.id if dist_obj else None,
            district_name=resolved_dist,
            occurred_at=occ_dt,
            severity=severity,
            severity_score=SEVERITY_SCORE_MAP.get(severity, 2),
            status=inc_status,
            description=sanitize_text(str(raw_desc or ""), 2000) or f"Imported from {ds.filename}",
            data_source=sanitize_text(payload.data_source_label, 200) or f"Imported: {ds.filename}",
            affected_population=aff_pop,
            is_demo_data=payload.mark_as_demo,
            dataset_id=ds.id,
            geom_wkt=f"POINT({lon} {lat})",
        )
        db.add(inc)
        imported_count += 1

    ds.imported_rows = imported_count
    ds.error_rows = len(import_errors)
    ds.field_mapping = json.dumps(mapping)
    ds.status = "Completed" if imported_count > 0 and not import_errors else ("Partial" if imported_count > 0 else "Failed")
    ds.is_demo_data = payload.mark_as_demo
    db.commit()

    if imported_count > 0:
        recalculate_all_risks(db)
    _log_audit(
        db,
        "IMPORT_DATASET",
        "Dataset",
        str(ds.id),
        details={"filename": ds.filename, "imported_rows": imported_count, "error_rows": len(import_errors)},
    )
    db.commit()

    return {
        "dataset_id": ds.id,
        "filename": ds.filename,
        "status": ds.status,
        "imported_rows": imported_count,
        "error_rows": len(import_errors),
        "errors": import_errors[:30],
    }


@router.get("/datasets", response_model=list[DatasetOut], tags=["Geographic Data Import"])
def list_datasets(db: Session = Depends(get_db)) -> list[DatasetOut]:
    rows = db.query(Dataset).order_by(Dataset.created_at.desc()).all()
    out = []
    for ds in rows:
        item = DatasetOut(
            id=ds.id,
            filename=ds.filename,
            file_format=ds.file_format,
            target_type=ds.target_type,
            file_size_bytes=ds.file_size_bytes,
            total_rows=ds.total_rows,
            imported_rows=ds.imported_rows,
            error_rows=ds.error_rows,
            warning_count=ds.warning_count,
            status=ds.status,
            uploaded_by=ds.uploaded_by,
            is_demo_data=ds.is_demo_data,
            created_at=ds.created_at,
            field_mapping=json.loads(ds.field_mapping) if ds.field_mapping else None,
            validation_summary=json.loads(ds.validation_summary) if ds.validation_summary else None,
        )
        out.append(item)
    return out


# ---------------------------------------------------------------------------
# 9. Analytics & Exports (CSV, Excel, PDF, Folium HTML)
# ---------------------------------------------------------------------------
@router.get("/analytics", tags=["Analytics & Reports"])
def get_analytics(
    district: Optional[str] = None,
    category: Optional[str] = None,
    severity: Optional[str] = None,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    q = db.query(Incident)
    if district and district != "All":
        q = q.filter(Incident.district_name == district)
    if category and category != "All":
        q = q.filter(Incident.category == category)
    if severity and severity != "All":
        q = q.filter(Incident.severity == severity)
    incidents = q.order_by(Incident.occurred_at.asc()).all()

    # Monthly / Weekly Trend
    by_month: dict[str, dict[str, int]] = defaultdict(lambda: {"total": 0, "critical": 0, "high": 0})
    for inc in incidents:
        key = inc.occurred_at.strftime("%Y-%m")
        by_month[key]["total"] += 1
        if inc.severity == "Critical":
            by_month[key]["critical"] += 1
        elif inc.severity == "High":
            by_month[key]["high"] += 1
    trends = [{"period": k, **v} for k, v in sorted(by_month.items())]

    # Category Distribution
    cat_counts = Counter(i.category for i in incidents)
    category_distribution = [{"category": k, "count": v} for k, v in cat_counts.most_common()]

    # Severity Distribution
    sev_counts = Counter(i.severity for i in incidents)
    severity_distribution = [
        {"severity": s, "count": sev_counts.get(s, 0)} for s in ("Critical", "High", "Moderate", "Low")
    ]

    # District Comparisons
    risks = get_latest_risk_assessments(db)
    resources = db.query(EmergencyResource).all()
    res_by_dist = Counter(r.district_name for r in resources)
    cap_by_dist: dict[str, int] = defaultdict(int)
    avail_by_dist: dict[str, int] = defaultdict(int)
    for r in resources:
        cap_by_dist[r.district_name] += r.capacity
        avail_by_dist[r.district_name] += r.available_capacity

    district_comparisons = []
    for r in risks:
        dname = r["district_name"]
        d_inc = [i for i in incidents if i.district_name == dname]
        district_comparisons.append(
            {
                "district": dname,
                "incidents": len(d_inc),
                "risk_score": r["risk_score"],
                "risk_level": r["risk_level"],
                "resources": res_by_dist.get(dname, 0),
                "total_capacity": cap_by_dist.get(dname, 0),
                "available_capacity": avail_by_dist.get(dname, 0),
            }
        )

    # Resource Availability by Category
    res_cat_summary: dict[str, dict[str, int]] = defaultdict(
        lambda: {"count": 0, "capacity": 0, "available": 0}
    )
    for r in resources:
        res_cat_summary[r.category]["count"] += 1
        res_cat_summary[r.category]["capacity"] += r.capacity
        res_cat_summary[r.category]["available"] += r.available_capacity
    resource_availability = [{"category": k, **v} for k, v in sorted(res_cat_summary.items())]

    hotspots = run_dbscan_hotspot_analysis(
        db,
        category=category if category and category != "All" else None,
        district_name=district if district and district != "All" else None,
    )

    return {
        "filters": {"district": district or "All", "category": category or "All", "severity": severity or "All"},
        "total_matching_incidents": len(incidents),
        "trends": trends,
        "category_distribution": category_distribution,
        "severity_distribution": severity_distribution,
        "district_comparisons": district_comparisons,
        "resource_availability": resource_availability,
        "hotspot_summary": {
            "cluster_count": hotspots["cluster_count"],
            "clusters": hotspots["clusters"],
            "time_comparison": hotspots["time_comparison"],
            "disclaimer": hotspots["disclaimer"],
        },
    }


@router.get("/reports/export/csv", tags=["Analytics & Reports"])
def export_csv(
    district: Optional[str] = None,
    category: Optional[str] = None,
    severity: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> Response:
    data = generate_csv_export(db, district, category, severity, status_filter)
    _log_audit(db, "EXPORT_CSV", "Report", details={"district": district, "category": category})
    db.commit()
    return Response(
        content=data,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="geoshield_incidents_report.csv"'},
    )


@router.get("/reports/export/excel", tags=["Analytics & Reports"])
def export_excel(
    district: Optional[str] = None,
    category: Optional[str] = None,
    severity: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> Response:
    data = generate_excel_export(db, district, category, severity, status_filter)
    _log_audit(db, "EXPORT_EXCEL", "Report", details={"district": district, "category": category})
    db.commit()
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": 'attachment; filename="geoshield_analytics_report.xlsx"'},
    )


@router.get("/reports/export/pdf", tags=["Analytics & Reports"])
def export_pdf(
    district: Optional[str] = None,
    category: Optional[str] = None,
    severity: Optional[str] = None,
    status_filter: Optional[str] = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> Response:
    data = generate_pdf_report(db, district, category, severity, status_filter)
    _log_audit(db, "EXPORT_PDF", "Report", details={"district": district, "category": category})
    db.commit()
    return Response(
        content=data,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="geoshield_disaster_intelligence_report.pdf"'},
    )


@router.get("/map/folium", response_class=HTMLResponse, tags=["GIS Map"])
def folium_interactive_map(db: Session = Depends(get_db)) -> HTMLResponse:
    """Return a standalone Folium interactive GIS HTML map."""
    return HTMLResponse(content=generate_folium_map_html(db))


# ---------------------------------------------------------------------------
# 10. Open Geographic Data Sources & Regional Search
# ---------------------------------------------------------------------------
@router.get("/datasources", tags=["Data Sources"])
def list_data_sources() -> dict[str, Any]:
    return {"count": len(OPEN_DATA_SOURCES), "sources": OPEN_DATA_SOURCES}


@router.get("/datasources/usgs-earthquakes", tags=["Data Sources"])
async def get_usgs_earthquakes() -> dict[str, Any]:
    return await fetch_usgs_regional_earthquakes()


@router.get("/datasources/geocode", tags=["Data Sources"])
def geocode_search(q: str = Query(..., min_length=2), db: Session = Depends(get_db)) -> dict[str, Any]:
    """Local instant geographic search across Krishna-Godavari districts, landmarks, incidents & facilities."""
    term = q.strip().lower()
    results: list[dict[str, Any]] = []

    for d in db.query(District).all():
        if term in d.name.lower() or (d.official_name and term in d.official_name.lower()) or term in d.code.lower():
            results.append(
                {
                    "type": "District",
                    "name": f"{d.name} ({d.code})",
                    "subtitle": d.official_name or d.region,
                    "latitude": d.centroid_lat,
                    "longitude": d.centroid_lon,
                    "zoom": 10,
                }
            )
    for inc in db.query(Incident).all():
        if term in inc.name.lower() or term in inc.district_name.lower() or term in inc.category.lower():
            results.append(
                {
                    "type": "Incident",
                    "name": inc.name,
                    "subtitle": f"{inc.category} • {inc.severity} • {inc.district_name}",
                    "latitude": inc.latitude,
                    "longitude": inc.longitude,
                    "zoom": 12,
                }
            )
    for res in db.query(EmergencyResource).all():
        if term in res.name.lower() or term in res.category.lower():
            results.append(
                {
                    "type": "Resource",
                    "name": res.name,
                    "subtitle": f"{res.category} • {res.district_name}",
                    "latitude": res.latitude,
                    "longitude": res.longitude,
                    "zoom": 12,
                }
            )

    return {"query": q, "results": results[:15]}


# ---------------------------------------------------------------------------
# 11. Settings & Audit Trail
# ---------------------------------------------------------------------------
@router.get("/settings/audit-logs", tags=["Settings"])
def list_audit_logs(limit: int = Query(default=40, ge=1, le=200), db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    logs = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).all()
    return [
        {
            "id": entry.id,
            "action": entry.action,
            "entity_type": entry.entity_type,
            "entity_id": entry.entity_id,
            "actor": entry.actor,
            "details": json.loads(entry.details) if entry.details else {},
            "created_at": entry.created_at.isoformat(),
        }
        for entry in logs
    ]


@router.post("/settings/reseed-demo", dependencies=[Depends(verify_api_key)], tags=["Settings"])
def reseed_demo_data(db: Session = Depends(get_db)) -> dict[str, Any]:
    """Ensure demonstration districts, incidents, and resources are present without duplicating."""
    counts = seed_database(db, force=True)
    return {"status": "ok", "added": counts}
