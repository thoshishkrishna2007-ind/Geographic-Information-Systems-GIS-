"""Explainable multi-factor disaster risk classification engine.

Produces transparent, rule-based historical and geographic exposure risk
classifications (0-100). Distinguishes historical risk classification from
real-time meteorological or geophysical disaster forecasting.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.models.models import District, Incident, RiskAssessment, RiskRule

RISK_DISCLAIMER = (
    "Historical & Geographic Exposure Classification Only: Scores combine recorded incident "
    "frequency, severity, recency, and static geographic exposure (coastal/river-basin). "
    "They do not represent real-time meteorological forecasting or probabilistic disaster prediction."
)


def classify_score(score: float, rule: RiskRule) -> str:
    """Map numeric risk score (0-100) to Low, Moderate, High, or Critical."""
    s = max(0.0, min(100.0, score))
    if s <= rule.low_max:
        return "Low"
    if s <= rule.moderate_max:
        return "Moderate"
    if s <= rule.high_max:
        return "High"
    return "Critical"


def get_active_risk_rule(db: Session) -> RiskRule:
    """Fetch active risk rule or create the default explainable rule."""
    rule = db.query(RiskRule).filter(RiskRule.is_active.is_(True)).first()
    if rule:
        return rule
    rule = RiskRule(
        name="Default Krishna-Godavari Multi-Hazard Risk Rule",
        description=(
            "Balanced explainable weighting across historical incident frequency (30%), "
            "severity (25%), recency (20%), geographic exposure (15%), and environmental "
            "indicators when available (10%, dynamically re-normalized if absent)."
        ),
        is_active=True,
        weight_frequency=0.30,
        weight_severity=0.25,
        weight_recency=0.20,
        weight_exposure=0.15,
        weight_environmental=0.10,
        low_max=24.0,
        moderate_max=44.0,
        high_max=69.0,
        critical_max=100.0,
        recency_window_days=90,
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)
    return rule


def compute_district_risk(
    district: District,
    incidents: list[Incident],
    max_incident_count: int,
    rule: RiskRule,
    reference_time: datetime | None = None,
    environmental_indicator: float | None = None,
) -> dict[str, Any]:
    """Compute an explainable 0-100 risk score and full breakdown for a single district."""
    now = reference_time or datetime.now(timezone.utc)
    if now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    count = len(incidents)
    active_count = sum(1 for i in incidents if i.status in {"Active", "Monitoring"})

    freq_denom = max(max_incident_count, 5)
    frequency_score = round(min(100.0, (count / freq_denom) * 100.0), 2) if count > 0 else 0.0

    if count > 0:
        avg_sev = sum(i.severity_score for i in incidents) / count
        critical_share = sum(1 for i in incidents if i.severity == "Critical") / count
        severity_score = round(min(100.0, ((avg_sev / 4.0) * 85.0) + (critical_share * 15.0)), 2)
    else:
        severity_score = 0.0

    window_days = max(rule.recency_window_days, 7)
    if count > 0:
        decay_scores = []
        for inc in incidents:
            occ = inc.occurred_at
            if occ.tzinfo is None:
                occ = occ.replace(tzinfo=timezone.utc)
            age_days = max(0.0, (now - occ).total_seconds() / 86400.0)
            decay = max(0.0, 1.0 - (age_days / window_days))
            decay_scores.append(decay * 100.0)
        mean_decay = sum(decay_scores) / len(decay_scores)
        active_boost = min(20.0, active_count * 5.0)
        recency_score = round(min(100.0, mean_decay * 0.85 + active_boost), 2)
    else:
        recency_score = 0.0

    elev_factor = max(0.0, min(1.0, 1.0 - (district.elevation_m / 60.0)))
    computed_geo_exp = (
        district.coastal_exposure * 0.40
        + district.river_basin_exposure * 0.45
        + elev_factor * 0.15
    ) * 100.0
    exposure_score = round(
        min(100.0, max(0.0, 0.5 * computed_geo_exp + 0.5 * district.baseline_exposure_index)), 2
    )

    env_available = environmental_indicator is not None
    env_score = round(max(0.0, min(100.0, environmental_indicator)), 2) if env_available else 0.0

    raw_weights = {
        "frequency": rule.weight_frequency,
        "severity": rule.weight_severity,
        "recency": rule.weight_recency,
        "exposure": rule.weight_exposure,
        "environmental": rule.weight_environmental if env_available else 0.0,
    }
    total_w = sum(raw_weights.values())
    if total_w <= 0:
        norm_weights = {
            "frequency": 0.35,
            "severity": 0.25,
            "recency": 0.20,
            "exposure": 0.20,
            "environmental": 0.0,
        }
    else:
        norm_weights = {k: v / total_w for k, v in raw_weights.items()}

    final_score = round(
        min(
            100.0,
            max(
                0.0,
                frequency_score * norm_weights["frequency"]
                + severity_score * norm_weights["severity"]
                + recency_score * norm_weights["recency"]
                + exposure_score * norm_weights["exposure"]
                + env_score * norm_weights["environmental"],
            ),
        ),
        2,
    )
    risk_level = classify_score(final_score, rule)

    factors = [
        {
            "factor": "Historical Incident Frequency",
            "raw_value": float(count),
            "normalized_score": frequency_score,
            "weight_applied": round(norm_weights["frequency"], 4),
            "weighted_contribution": round(frequency_score * norm_weights["frequency"], 2),
            "available": True,
            "note": f"{count} recorded incident(s) relative to regional scale ({freq_denom}).",
        },
        {
            "factor": "Incident Severity Profile",
            "raw_value": round(sum(i.severity_score for i in incidents) / count, 2) if count else 0.0,
            "normalized_score": severity_score,
            "weight_applied": round(norm_weights["severity"], 4),
            "weighted_contribution": round(severity_score * norm_weights["severity"], 2),
            "available": count > 0,
            "note": f"Mean severity index across {count} record(s), weighted toward Critical events.",
        },
        {
            "factor": "Temporal Recency & Active Load",
            "raw_value": float(active_count),
            "normalized_score": recency_score,
            "weight_applied": round(norm_weights["recency"], 4),
            "weighted_contribution": round(recency_score * norm_weights["recency"], 2),
            "available": count > 0,
            "note": f"{active_count} active/monitoring event(s) evaluated over a {window_days}-day decay window.",
        },
        {
            "factor": "Geographic Basin & Coastal Exposure",
            "raw_value": round(district.baseline_exposure_index, 1),
            "normalized_score": exposure_score,
            "weight_applied": round(norm_weights["exposure"], 4),
            "weighted_contribution": round(exposure_score * norm_weights["exposure"], 2),
            "available": True,
            "note": (
                f"Coastal index {district.coastal_exposure:.2f}, river-basin index "
                f"{district.river_basin_exposure:.2f}, mean elevation {district.elevation_m:.0f}m."
            ),
        },
        {
            "factor": "Live Environmental Telemetry",
            "raw_value": environmental_indicator,
            "normalized_score": env_score,
            "weight_applied": round(norm_weights["environmental"], 4),
            "weighted_contribution": round(env_score * norm_weights["environmental"], 2),
            "available": env_available,
            "note": (
                "Live environmental feed integrated."
                if env_available
                else "Unavailable in local offline dataset — weight dynamically redistributed across available indicators without fabrication."
            ),
        },
    ]

    data_availability = {
        "historical_incidents_available": count > 0,
        "geographic_exposure_available": True,
        "environmental_telemetry_available": env_available,
        "available_factor_count": 5 if env_available else 4,
        "total_factor_count": 5,
        "contains_demo_records": any(i.is_demo_data for i in incidents),
    }

    explanation = (
        f"{district.name} scored {final_score:.1f}/100 ({risk_level}) based on {count} historical "
        f"incident(s) ({active_count} active/monitoring), severity index {severity_score:.1f}, "
        f"recency index {recency_score:.1f}, and Krishna-Godavari geographic exposure {exposure_score:.1f}. "
        f"Environmental sensor telemetry is not fabricated; its {rule.weight_environmental*100:.0f}% weight "
        f"was transparently re-normalized across available evidence."
    )

    return {
        "district_id": district.id,
        "district_code": district.code,
        "district_name": district.name,
        "risk_score": final_score,
        "risk_level": risk_level,
        "frequency_score": frequency_score,
        "severity_score": severity_score,
        "recency_score": recency_score,
        "exposure_score": exposure_score,
        "environmental_score": env_score if env_available else None,
        "incident_count": count,
        "active_incident_count": active_count,
        "contributing_factors": factors,
        "data_availability": data_availability,
        "explanation": explanation,
        "disclaimer": RISK_DISCLAIMER,
        "last_calculated_at": now,
    }


def recalculate_all_risks(db: Session) -> list[dict[str, Any]]:
    """Recalculate and persist risk assessments for all districts using the active rule."""
    rule = get_active_risk_rule(db)
    districts = db.query(District).order_by(District.name.asc()).all()
    all_incidents = db.query(Incident).all()

    by_district: dict[int, list[Incident]] = {d.id: [] for d in districts}
    for inc in all_incidents:
        if inc.district_id in by_district:
            by_district[inc.district_id].append(inc)

    max_cnt = max((len(v) for v in by_district.values()), default=1)
    now = datetime.now(timezone.utc)
    results: list[dict[str, Any]] = []

    for dist in districts:
        res = compute_district_risk(dist, by_district[dist.id], max_cnt, rule, reference_time=now)
        assessment = RiskAssessment(
            district_id=dist.id,
            rule_id=rule.id,
            risk_score=res["risk_score"],
            risk_level=res["risk_level"],
            frequency_score=res["frequency_score"],
            severity_score=res["severity_score"],
            recency_score=res["recency_score"],
            exposure_score=res["exposure_score"],
            environmental_score=res["environmental_score"],
            incident_count=res["incident_count"],
            active_incident_count=res["active_incident_count"],
            data_availability=json.dumps(res["data_availability"]),
            explanation=res["explanation"],
            calculated_at=now,
        )
        db.add(assessment)
        results.append(res)

    db.commit()
    return results


def get_latest_risk_assessments(db: Session) -> list[dict[str, Any]]:
    """Return latest explainable risk breakdown for all districts (calculating if empty)."""
    rule = get_active_risk_rule(db)
    districts = db.query(District).order_by(District.name.asc()).all()
    if not districts:
        return []

    existing = db.query(RiskAssessment).first()
    if not existing:
        return recalculate_all_risks(db)

    all_incidents = db.query(Incident).all()
    by_district: dict[int, list[Incident]] = {d.id: [] for d in districts}
    for inc in all_incidents:
        if inc.district_id in by_district:
            by_district[inc.district_id].append(inc)
    max_cnt = max((len(v) for v in by_district.values()), default=1)

    results = []
    for dist in districts:
        latest = (
            db.query(RiskAssessment)
            .filter(RiskAssessment.district_id == dist.id)
            .order_by(RiskAssessment.calculated_at.desc())
            .first()
        )
        ref_time = latest.calculated_at if latest else datetime.now(timezone.utc)
        res = compute_district_risk(dist, by_district[dist.id], max_cnt, rule, reference_time=ref_time)
        results.append(res)
    results.sort(key=lambda r: r["risk_score"], reverse=True)
    return results
