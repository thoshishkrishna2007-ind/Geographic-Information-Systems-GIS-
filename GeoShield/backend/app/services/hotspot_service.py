"""Real Geographic Hotspot Analysis using scikit-learn DBSCAN (Haversine metric).

Uses Earth-surface spherical distance (radians) so epsilon is specified directly in
kilometers without planar distortion.
"""

from __future__ import annotations

from collections import Counter
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import numpy as np
from sklearn.cluster import DBSCAN
from sqlalchemy.orm import Session

from app.models.models import District, Incident
from app.services.geo_service import haversine_km

EARTH_RADIUS_KM = 6371.0088

HOTSPOT_DISCLAIMER = (
    "Analytical Notice: Spatial hotspots reflect historical concentration of recorded incidents "
    "(including clearly marked synthetic DEMO DATA). Historical clustering does NOT automatically "
    "predict future disaster occurrence."
)


def run_dbscan_hotspot_analysis(
    db: Session,
    eps_km: float = 28.0,
    min_samples: int = 2,
    category: Optional[str] = None,
    district_name: Optional[str] = None,
    days_window: Optional[int] = None,
) -> dict[str, Any]:
    """Execute DBSCAN geographic clustering, density heat points, and temporal comparisons."""
    query = db.query(Incident)
    if category and category != "All":
        query = query.filter(Incident.category == category)
    if district_name and district_name != "All":
        query = query.filter(Incident.district_name == district_name)
    if days_window and days_window > 0:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days_window)
        query = query.filter(Incident.occurred_at >= cutoff)

    incidents = query.order_by(Incident.occurred_at.desc()).all()

    if not incidents:
        return {
            "parameters": {
                "algorithm": "DBSCAN (Haversine Spherical Metric)",
                "eps_km": eps_km,
                "min_samples": min_samples,
                "category_filter": category or "All",
                "district_filter": district_name or "All",
                "days_window": days_window,
            },
            "total_incidents_analyzed": 0,
            "cluster_count": 0,
            "noise_points": 0,
            "clusters": [],
            "heatmap_points": [],
            "district_concentrations": [],
            "time_comparison": {"recent_30d": 0, "prior_30d": 0, "percent_change": 0.0},
            "disclaimer": HOTSPOT_DISCLAIMER,
        }

    coords_deg = np.array([[inc.latitude, inc.longitude] for inc in incidents], dtype=float)
    coords_rad = np.radians(coords_deg)
    eps_rad = max(0.5, eps_km) / EARTH_RADIUS_KM

    model = DBSCAN(eps=eps_rad, min_samples=max(2, min_samples), metric="haversine")
    labels = model.fit_predict(coords_rad)

    unique_clusters = sorted(lbl for lbl in set(labels) if lbl != -1)
    noise_count = int(np.sum(labels == -1))

    clusters: list[dict[str, Any]] = []
    for cid in unique_clusters:
        member_indices = np.where(labels == cid)[0]
        members = [incidents[int(i)] for i in member_indices]
        center_lat = float(np.mean([m.latitude for m in members]))
        center_lon = float(np.mean([m.longitude for m in members]))
        radius_km = max(
            (haversine_km(center_lat, center_lon, m.latitude, m.longitude) for m in members),
            default=2.0,
        )
        cat_counts = Counter(m.category for m in members)
        sev_counts = Counter(m.severity for m in members)
        dist_counts = Counter(m.district_name for m in members)
        dominant_category = cat_counts.most_common(1)[0][0]
        primary_district = dist_counts.most_common(1)[0][0]
        avg_sev = sum(m.severity_score for m in members) / len(members)
        density_score = round(min(100.0, (len(members) * 14.0) + (avg_sev * 10.0)), 1)

        clusters.append(
            {
                "cluster_id": f"HS-{cid + 1:02d}",
                "numeric_id": int(cid + 1),
                "incident_count": len(members),
                "dominant_category": dominant_category,
                "primary_district": primary_district,
                "districts_involved": sorted(dist_counts.keys()),
                "center_lat": round(center_lat, 5),
                "center_lon": round(center_lon, 5),
                "radius_km": round(max(radius_km, 3.5), 2),
                "density_index": density_score,
                "average_severity_score": round(avg_sev, 2),
                "risk_distribution": {
                    "Critical": sev_counts.get("Critical", 0),
                    "High": sev_counts.get("High", 0),
                    "Moderate": sev_counts.get("Moderate", 0),
                    "Low": sev_counts.get("Low", 0),
                },
                "category_breakdown": dict(cat_counts),
                "incident_ids": [m.id for m in members],
            }
        )

    clusters.sort(key=lambda c: (c["incident_count"], c["density_index"]), reverse=True)

    # Heatmap points: [lat, lon, intensity (0.25..1.0)]
    heatmap_points = [
        {
            "lat": inc.latitude,
            "lon": inc.longitude,
            "intensity": round(min(1.0, 0.2 + (inc.severity_score * 0.2)), 2),
            "category": inc.category,
            "severity": inc.severity,
        }
        for inc in incidents
    ]

    # District-level incident concentration (density per 1,000 sq km)
    districts_by_name = {d.name: d for d in db.query(District).all()}
    dist_counter = Counter(inc.district_name for inc in incidents)
    district_concentrations = []
    for dname, cnt in dist_counter.most_common():
        dobj = districts_by_name.get(dname)
        area = dobj.area_sq_km if dobj and dobj.area_sq_km > 0 else 2500.0
        crit_cnt = sum(1 for i in incidents if i.district_name == dname and i.severity == "Critical")
        district_concentrations.append(
            {
                "district_name": dname,
                "incident_count": cnt,
                "critical_count": crit_cnt,
                "area_sq_km": round(area, 1),
                "density_per_1000_sq_km": round((cnt / area) * 1000.0, 2),
            }
        )

    # Time-based comparison: recent 30 days vs prior 30 days
    now = datetime.now(timezone.utc)
    t30 = now - timedelta(days=30)
    t60 = now - timedelta(days=60)
    recent_30 = 0
    prior_30 = 0
    for inc in incidents:
        occ = inc.occurred_at
        if occ.tzinfo is None:
            occ = occ.replace(tzinfo=timezone.utc)
        if occ >= t30:
            recent_30 += 1
        elif t60 <= occ < t30:
            prior_30 += 1
    if prior_30 > 0:
        pct_change = round(((recent_30 - prior_30) / prior_30) * 100.0, 1)
    else:
        pct_change = 100.0 if recent_30 > 0 else 0.0

    return {
        "parameters": {
            "algorithm": "DBSCAN (Haversine Spherical Metric)",
            "eps_km": eps_km,
            "min_samples": min_samples,
            "category_filter": category or "All",
            "district_filter": district_name or "All",
            "days_window": days_window,
        },
        "total_incidents_analyzed": len(incidents),
        "cluster_count": len(clusters),
        "noise_points": noise_count,
        "clusters": clusters,
        "heatmap_points": heatmap_points,
        "district_concentrations": district_concentrations,
        "time_comparison": {
            "recent_30d": recent_30,
            "prior_30d": prior_30,
            "percent_change": pct_change,
        },
        "disclaimer": HOTSPOT_DISCLAIMER,
    }
