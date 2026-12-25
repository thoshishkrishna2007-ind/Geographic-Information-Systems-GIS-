"""Automated API, GIS, Risk, Hotspot, Import, and Report tests for GeoShield."""

from __future__ import annotations

import io
import json
from pathlib import Path

from app.models.models import Incident, RiskRule
from app.services.risk_service import classify_score

SAMPLE_DIR = Path(__file__).resolve().parents[1] / "data" / "sample"


def test_01_backend_health(test_client):
    tc, _ = test_client
    resp = tc.get("/api/v1/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "healthy"
    assert body["application"] == "GeoShield"
    assert body["counts"]["districts"] == 8
    assert body["counts"]["incidents"] >= 30
    assert body["counts"]["resources"] >= 15


def test_02_dashboard_summary_database_driven(test_client):
    tc, _ = test_client
    resp = tc.get("/api/v1/dashboard/summary")
    assert resp.status_code == 200
    data = resp.json()
    assert data["kpis"]["total_incidents"] >= 30
    assert data["kpis"]["emergency_resources"] >= 15
    assert data["demo_data_notice"]["contains_demo_data"] is True
    assert len(data["district_statistics"]) == 8
    assert len(data["category_distribution"]) >= 5


def test_03_incident_crud_and_district_relationship(test_client):
    tc, TestingSession = test_client
    payload = {
        "name": "Automated Test Vijayawada Canal Surge",
        "category": "Flood",
        "latitude": 16.5180,
        "longitude": 80.6350,
        "severity": "Critical",
        "status": "Active",
        "affected_population": 2500,
        "data_source": "Pytest Suite",
        "description": "Automated CRUD incident inside Vijayawada polygon.",
    }
    res_create = tc.post("/api/v1/incidents", json=payload)
    assert res_create.status_code == 201
    created = res_create.json()
    inc_id = created["id"]
    assert created["district_name"] == "Vijayawada"
    assert created["district_id"] is not None
    assert created["geom_wkt"] == "POINT(80.635 16.518)"

    with TestingSession() as db:
        inc_row = db.query(Incident).filter(Incident.id == inc_id).first()
        assert inc_row is not None
        assert inc_row.district_ref is not None
        assert inc_row.district_ref.name == "Vijayawada"

    res_get = tc.get(f"/api/v1/incidents/{inc_id}")
    assert res_get.status_code == 200
    assert res_get.json()["name"] == "Automated Test Vijayawada Canal Surge"

    res_upd = tc.put(
        f"/api/v1/incidents/{inc_id}",
        json={"status": "Contained", "severity": "High"},
    )
    assert res_upd.status_code == 200
    assert res_upd.json()["status"] == "Contained"
    assert res_upd.json()["severity_score"] == 3

    res_del = tc.delete(f"/api/v1/incidents/{inc_id}")
    assert res_del.status_code == 200
    assert res_del.json()["deleted"] is True
    assert tc.get(f"/api/v1/incidents/{inc_id}").status_code == 404


def test_04_coordinate_validation(test_client):
    tc, _ = test_client
    bad_lat = {
        "name": "Invalid Latitude Test",
        "category": "Flood",
        "latitude": 125.5,
        "longitude": 80.6,
        "severity": "Low",
    }
    assert tc.post("/api/v1/incidents", json=bad_lat).status_code == 422

    bad_lon = {
        "name": "Invalid Longitude Test",
        "category": "Cyclone",
        "latitude": 16.5,
        "longitude": -210.0,
        "severity": "High",
    }
    assert tc.post("/api/v1/incidents", json=bad_lon).status_code == 422


def test_05_geographic_filters(test_client):
    tc, _ = test_client
    r_dist = tc.get("/api/v1/incidents", params={"district": "Konaseema"})
    assert r_dist.status_code == 200
    items = r_dist.json()["items"]
    assert len(items) >= 4
    assert all(i["district_name"] == "Konaseema" for i in items)

    r_bbox = tc.get(
        "/api/v1/incidents",
        params={"min_lat": 16.45, "max_lat": 16.60, "min_lon": 80.55, "max_lon": 80.75},
    )
    assert r_bbox.status_code == 200
    bbox_items = r_bbox.json()["items"]
    assert len(bbox_items) >= 3
    for item in bbox_items:
        assert 16.45 <= item["latitude"] <= 16.60
        assert 80.55 <= item["longitude"] <= 80.75


def test_06_csv_upload_preview_and_import(test_client):
    tc, _ = test_client
    csv_bytes = (
        "title,hazard,lat,lon,district,severity,status\n"
        "CSV Test Flood 1,Flood,16.5200,80.6400,Vijayawada,High,Active\n"
        "CSV Test Bad Row,Flood,999.0,80.6400,Vijayawada,Low,Active\n"
    ).encode("utf-8")

    up = tc.post(
        "/api/v1/datasets/upload",
        files={"file": ("pytest_sample.csv", io.BytesIO(csv_bytes), "text/csv")},
    )
    assert up.status_code == 200
    up_body = up.json()
    assert up_body["file_format"] == "CSV"
    assert up_body["valid_coordinate_rows"] == 1
    assert up_body["error_count"] >= 1
    ds_id = up_body["dataset_id"]

    conf = tc.post(
        f"/api/v1/datasets/{ds_id}/confirm",
        json={
            "field_mapping": up_body["detected_mapping"],
            "data_source_label": "Pytest CSV Import",
            "mark_as_demo": True,
        },
    )
    assert conf.status_code == 200
    conf_body = conf.json()
    assert conf_body["imported_rows"] == 1
    assert conf_body["error_rows"] == 1
    assert conf_body["status"] == "Partial"

    hist = tc.get("/api/v1/datasets")
    assert hist.status_code == 200
    assert any(d["id"] == ds_id for d in hist.json())


def test_07_valid_and_invalid_geojson_uploads(test_client):
    tc, _ = test_client
    bad_json = tc.post(
        "/api/v1/datasets/upload",
        files={"file": ("broken.geojson", io.BytesIO(b"{malformed"), "application/geo+json")},
    )
    assert bad_json.status_code == 400

    empty_fc = json.dumps({"type": "FeatureCollection", "features": []}).encode("utf-8")
    r_empty = tc.post(
        "/api/v1/datasets/upload",
        files={"file": ("empty.geojson", io.BytesIO(empty_fc), "application/geo+json")},
    )
    assert r_empty.status_code == 400

    r_ext = tc.post(
        "/api/v1/datasets/upload",
        files={"file": ("unsupported.txt", io.BytesIO(b"plain text"), "text/plain")},
    )
    assert r_ext.status_code == 400

    sample_geo = (SAMPLE_DIR / "sample_incidents.geojson").read_bytes()
    r_ok = tc.post(
        "/api/v1/datasets/upload",
        files={"file": ("sample_incidents.geojson", io.BytesIO(sample_geo), "application/geo+json")},
    )
    assert r_ok.status_code == 200
    assert r_ok.json()["valid_coordinate_rows"] == 3


def test_08_risk_scoring_and_thresholds(test_client):
    tc, _ = test_client
    rule = RiskRule(low_max=24.0, moderate_max=44.0, high_max=69.0, critical_max=100.0)
    assert classify_score(0.0, rule) == "Low"
    assert classify_score(24.0, rule) == "Low"
    assert classify_score(24.5, rule) == "Moderate"
    assert classify_score(44.0, rule) == "Moderate"
    assert classify_score(45.0, rule) == "High"
    assert classify_score(69.0, rule) == "High"
    assert classify_score(70.0, rule) == "Critical"
    assert classify_score(100.0, rule) == "Critical"

    resp = tc.get("/api/v1/risk/assessments")
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["assessments"]) == 8
    first = body["assessments"][0]
    assert 0.0 <= first["risk_score"] <= 100.0
    assert first["risk_level"] in {"Low", "Moderate", "High", "Critical"}
    assert len(first["contributing_factors"]) == 5
    assert first["data_availability"]["environmental_telemetry_available"] is False

    bad_rule = tc.put(
        "/api/v1/risk/rules",
        json={
            "weight_frequency": 0.3,
            "weight_severity": 0.3,
            "weight_recency": 0.2,
            "weight_exposure": 0.2,
            "weight_environmental": 0.0,
            "low_max": 50.0,
            "moderate_max": 40.0,
            "high_max": 70.0,
            "critical_max": 100.0,
            "recency_window_days": 90,
        },
    )
    assert bad_rule.status_code == 422


def test_09_hotspot_dbscan_clustering(test_client):
    tc, _ = test_client
    resp = tc.get("/api/v1/hotspots", params={"eps_km": 30, "min_samples": 2})
    assert resp.status_code == 200
    body = resp.json()
    assert body["total_incidents_analyzed"] >= 30
    assert body["cluster_count"] >= 2
    assert len(body["heatmap_points"]) == body["total_incidents_analyzed"]
    assert "not automatically predict" in body["disclaimer"].lower()
    assert body["clusters"][0]["incident_count"] >= 2


def test_10_emergency_resource_crud(test_client):
    tc, _ = test_client
    r_create = tc.post(
        "/api/v1/resources",
        json={
            "name": "Pytest Emergency Shelter",
            "category": "Shelter",
            "latitude": 16.5780,
            "longitude": 82.0050,
            "capacity": 400,
            "available_capacity": 280,
            "status": "Operational",
            "contact_info": "DEMO-TEST-ONLY",
        },
    )
    assert r_create.status_code == 201
    res_id = r_create.json()["id"]
    assert r_create.json()["district_name"] == "Konaseema"

    r_upd = tc.put(f"/api/v1/resources/{res_id}", json={"available_capacity": 200, "status": "Limited"})
    assert r_upd.status_code == 200
    assert r_upd.json()["status"] == "Limited"

    r_del = tc.delete(f"/api/v1/resources/{res_id}")
    assert r_del.status_code == 200
    assert r_del.json()["deleted"] is True


def test_11_analytics_and_exports_pdf_excel_csv_folium(test_client):
    tc, _ = test_client
    r_ana = tc.get("/api/v1/analytics", params={"district": "All"})
    assert r_ana.status_code == 200
    assert len(r_ana.json()["district_comparisons"]) == 8

    r_pdf = tc.get("/api/v1/reports/export/pdf")
    assert r_pdf.status_code == 200
    assert r_pdf.headers["content-type"].startswith("application/pdf")
    assert r_pdf.content.startswith(b"%PDF")
    assert len(r_pdf.content) > 5000

    r_xlsx = tc.get("/api/v1/reports/export/excel")
    assert r_xlsx.status_code == 200
    assert r_xlsx.content.startswith(b"PK")

    r_csv = tc.get("/api/v1/reports/export/csv")
    assert r_csv.status_code == 200
    assert "Incident Code" in r_csv.text

    r_fol = tc.get("/api/v1/map/folium")
    assert r_fol.status_code == 200
    assert "leaflet" in r_fol.text.lower()


def test_12_api_error_handling_and_datasources(test_client):
    tc, _ = test_client
    assert tc.get("/api/v1/incidents/999999").status_code == 404
    assert tc.delete("/api/v1/resources/999999").status_code == 404
    assert tc.post("/api/v1/datasets/999999/confirm", json={}).status_code == 404

    r_ds = tc.get("/api/v1/datasources")
    assert r_ds.status_code == 200
    assert r_ds.json()["count"] >= 13

    r_geo = tc.get("/api/v1/datasources/geocode", params={"q": "Vijayawada"})
    assert r_geo.status_code == 200
    assert len(r_geo.json()["results"]) >= 1
