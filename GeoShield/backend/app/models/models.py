"""GeoShield SQLAlchemy ORM models with PostgreSQL/PostGIS and SQLite compatibility."""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.config import get_settings
from app.core.database import Base

_settings = get_settings()

# Optional native PostGIS Geometry columns when running against PostgreSQL
if _settings.is_postgres:
    from geoalchemy2 import Geometry  # pragma: no cover

    def _point_geom_col():  # pragma: no cover
        return mapped_column(Geometry(geometry_type="POINT", srid=4326), nullable=True)

    def _poly_geom_col():  # pragma: no cover
        return mapped_column(Geometry(geometry_type="GEOMETRY", srid=4326), nullable=True)
else:
    def _point_geom_col():
        return mapped_column(Text, nullable=True)

    def _poly_geom_col():
        return mapped_column(Text, nullable=True)


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class District(Base):
    """Administrative district boundaries and geographic exposure profile."""

    __tablename__ = "districts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    official_name: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)
    state: Mapped[str] = mapped_column(String(100), default="Andhra Pradesh", nullable=False)
    region: Mapped[str] = mapped_column(String(120), default="Krishna-Godavari Basin", nullable=False)

    centroid_lat: Mapped[float] = mapped_column(Float, nullable=False)
    centroid_lon: Mapped[float] = mapped_column(Float, nullable=False)
    area_sq_km: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    population: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    elevation_m: Mapped[float] = mapped_column(Float, default=15.0, nullable=False)

    coastal_exposure: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    river_basin_exposure: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    baseline_exposure_index: Mapped[float] = mapped_column(Float, default=50.0, nullable=False)

    geojson_geometry: Mapped[str] = mapped_column(Text, nullable=False)
    geom: Mapped[Optional[str]] = _poly_geom_col()
    boundary_source: Mapped[str] = mapped_column(
        String(255), default="Natural Earth / geoBoundaries Reference", nullable=False
    )
    is_demo_data: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    incidents: Mapped[list["Incident"]] = relationship(back_populates="district_ref")
    resources: Mapped[list["EmergencyResource"]] = relationship(back_populates="district_ref")
    risk_assessments: Mapped[list["RiskAssessment"]] = relationship(
        back_populates="district_ref", cascade="all, delete-orphan"
    )


class Dataset(Base):
    """Imported geographic datasets and validation metadata."""

    __tablename__ = "datasets"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_path: Mapped[str] = mapped_column(String(500), nullable=False)
    file_format: Mapped[str] = mapped_column(String(32), nullable=False)
    target_type: Mapped[str] = mapped_column(String(32), default="incidents", nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    total_rows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    imported_rows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_rows: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    warning_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    field_mapping: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    validation_summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(String(32), default="Previewed", nullable=False)
    uploaded_by: Mapped[str] = mapped_column(String(120), default="GIS Analyst", nullable=False)
    is_demo_data: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    incidents: Mapped[list["Incident"]] = relationship(back_populates="dataset_ref")


class Incident(Base):
    """Disaster incidents with spatial coordinates and district linkage."""

    __tablename__ = "incidents"
    __table_args__ = (
        CheckConstraint("latitude >= -90.0 AND latitude <= 90.0", name="ck_incident_lat"),
        CheckConstraint("longitude >= -180.0 AND longitude <= 180.0", name="ck_incident_lon"),
        CheckConstraint("severity_score >= 1 AND severity_score <= 4", name="ck_incident_sev"),
        Index("ix_incidents_category_status", "category", "status"),
        Index("ix_incidents_district_time", "district_id", "occurred_at"),
        Index("ix_incidents_coords", "latitude", "longitude"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    incident_code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(220), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)

    district_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("districts.id", ondelete="SET NULL"), nullable=True, index=True
    )
    district_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)

    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False, index=True
    )
    severity: Mapped[str] = mapped_column(String(24), nullable=False, index=True)
    severity_score: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    status: Mapped[str] = mapped_column(String(24), default="Active", nullable=False, index=True)

    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    data_source: Mapped[str] = mapped_column(
        String(200), default="Manual Entry", nullable=False
    )
    affected_population: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_demo_data: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)

    dataset_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("datasets.id", ondelete="SET NULL"), nullable=True
    )
    geom_wkt: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    geom: Mapped[Optional[str]] = _point_geom_col()

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    district_ref: Mapped[Optional["District"]] = relationship(back_populates="incidents")
    dataset_ref: Mapped[Optional["Dataset"]] = relationship(back_populates="incidents")


class EmergencyResource(Base):
    """Emergency response facilities (hospitals, shelters, relief centres, fire stations)."""

    __tablename__ = "emergency_resources"
    __table_args__ = (
        CheckConstraint("latitude >= -90.0 AND latitude <= 90.0", name="ck_resource_lat"),
        CheckConstraint("longitude >= -180.0 AND longitude <= 180.0", name="ck_resource_lon"),
        Index("ix_resources_category_district", "category", "district_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    resource_code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(220), nullable=False, index=True)
    category: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    latitude: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)

    district_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("districts.id", ondelete="SET NULL"), nullable=True, index=True
    )
    district_name: Mapped[str] = mapped_column(String(120), nullable=False, index=True)

    capacity: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    available_capacity: Mapped[int] = mapped_column(Integer, default=50, nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="Operational", nullable=False)
    contact_info: Mapped[str] = mapped_column(
        String(200), default="Not provided", nullable=False
    )
    address: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    data_source: Mapped[str] = mapped_column(
        String(200), default="Manual Entry", nullable=False
    )
    is_demo_data: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    geom_wkt: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    geom: Mapped[Optional[str]] = _point_geom_col()

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    district_ref: Mapped[Optional["District"]] = relationship(back_populates="resources")


class RiskRule(Base):
    """Configurable weights and classification thresholds for explainable risk scoring."""

    __tablename__ = "risk_rules"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    weight_frequency: Mapped[float] = mapped_column(Float, default=0.30, nullable=False)
    weight_severity: Mapped[float] = mapped_column(Float, default=0.25, nullable=False)
    weight_recency: Mapped[float] = mapped_column(Float, default=0.20, nullable=False)
    weight_exposure: Mapped[float] = mapped_column(Float, default=0.15, nullable=False)
    weight_environmental: Mapped[float] = mapped_column(Float, default=0.10, nullable=False)

    low_max: Mapped[float] = mapped_column(Float, default=24.0, nullable=False)
    moderate_max: Mapped[float] = mapped_column(Float, default=44.0, nullable=False)
    high_max: Mapped[float] = mapped_column(Float, default=69.0, nullable=False)
    critical_max: Mapped[float] = mapped_column(Float, default=100.0, nullable=False)

    recency_window_days: Mapped[int] = mapped_column(Integer, default=90, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, onupdate=utcnow
    )

    assessments: Mapped[list["RiskAssessment"]] = relationship(back_populates="rule_ref")


class RiskAssessment(Base):
    """Persisted district-level explainable risk classification results."""

    __tablename__ = "risk_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    district_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("districts.id", ondelete="CASCADE"), nullable=False, index=True
    )
    rule_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("risk_rules.id", ondelete="CASCADE"), nullable=False
    )

    risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    risk_level: Mapped[str] = mapped_column(String(24), nullable=False, index=True)

    frequency_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    severity_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    recency_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    exposure_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    environmental_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    incident_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    active_incident_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    data_availability: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    calculated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False
    )

    district_ref: Mapped["District"] = relationship(back_populates="risk_assessments")
    rule_ref: Mapped["RiskRule"] = relationship(back_populates="assessments")


class User(Base):
    """System operators / academic users for audit attribution."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, nullable=False, index=True)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    role: Mapped[str] = mapped_column(String(40), default="Analyst", nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(180), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AuditLog(Base):
    """Immutable log of data mutations, risk recalculations, and report exports."""

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    action: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    entity_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    entity_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    actor: Mapped[str] = mapped_column(String(120), default="System", nullable=False)
    details: Mapped[str] = mapped_column(Text, default="{}", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utcnow, nullable=False, index=True
    )
