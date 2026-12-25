"""Pydantic v2 request/response models and strict geographic validation."""

from datetime import datetime
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

INCIDENT_CATEGORIES = (
    "Flood",
    "Cyclone",
    "Landslide",
    "Drought",
    "Earthquake",
    "Fire",
    "Other",
)
SEVERITY_LEVELS = ("Low", "Moderate", "High", "Critical")
INCIDENT_STATUSES = ("Active", "Monitoring", "Contained", "Resolved")
RESOURCE_CATEGORIES = (
    "Hospital",
    "Medical Centre",
    "Shelter",
    "Relief Centre",
    "Fire Station",
    "Emergency Response Facility",
)
RESOURCE_STATUSES = ("Operational", "Limited", "Standby", "Offline")

SEVERITY_SCORE_MAP = {"Low": 1, "Moderate": 2, "High": 3, "Critical": 4}


class IncidentBase(BaseModel):
    name: str = Field(..., min_length=3, max_length=220)
    category: Literal["Flood", "Cyclone", "Landslide", "Drought", "Earthquake", "Fire", "Other"]
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    district_name: Optional[str] = Field(default=None, max_length=120)
    occurred_at: Optional[datetime] = None
    severity: Literal["Low", "Moderate", "High", "Critical"] = "Moderate"
    status: Literal["Active", "Monitoring", "Contained", "Resolved"] = "Active"
    description: str = Field(default="", max_length=2000)
    data_source: str = Field(default="Manual Entry", max_length=200)
    affected_population: int = Field(default=0, ge=0)
    is_demo_data: bool = False

    @field_validator("latitude", "longitude")
    @classmethod
    def reject_nan(cls, v: float) -> float:
        if v != v:  # NaN check
            raise ValueError("Coordinate cannot be NaN")
        return round(float(v), 6)


class IncidentCreate(IncidentBase):
    pass


class IncidentUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=3, max_length=220)
    category: Optional[
        Literal["Flood", "Cyclone", "Landslide", "Drought", "Earthquake", "Fire", "Other"]
    ] = None
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    district_name: Optional[str] = Field(default=None, max_length=120)
    occurred_at: Optional[datetime] = None
    severity: Optional[Literal["Low", "Moderate", "High", "Critical"]] = None
    status: Optional[Literal["Active", "Monitoring", "Contained", "Resolved"]] = None
    description: Optional[str] = Field(default=None, max_length=2000)
    data_source: Optional[str] = Field(default=None, max_length=200)
    affected_population: Optional[int] = Field(default=None, ge=0)


class IncidentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    incident_code: str
    name: str
    category: str
    latitude: float
    longitude: float
    district_id: Optional[int]
    district_name: str
    occurred_at: datetime
    severity: str
    severity_score: int
    status: str
    description: str
    data_source: str
    affected_population: int
    is_demo_data: bool
    dataset_id: Optional[int]
    geom_wkt: Optional[str]
    created_at: datetime
    updated_at: datetime


class PaginatedIncidents(BaseModel):
    items: list[IncidentOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class ResourceBase(BaseModel):
    name: str = Field(..., min_length=3, max_length=220)
    category: Literal[
        "Hospital",
        "Medical Centre",
        "Shelter",
        "Relief Centre",
        "Fire Station",
        "Emergency Response Facility",
    ]
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    district_name: Optional[str] = Field(default=None, max_length=120)
    capacity: int = Field(default=100, ge=0)
    available_capacity: int = Field(default=50, ge=0)
    status: Literal["Operational", "Limited", "Standby", "Offline"] = "Operational"
    contact_info: str = Field(default="Not provided", max_length=200)
    address: str = Field(default="", max_length=300)
    notes: str = Field(default="", max_length=1500)
    data_source: str = Field(default="Manual Entry", max_length=200)
    is_demo_data: bool = False


class ResourceCreate(ResourceBase):
    pass


class ResourceUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=3, max_length=220)
    category: Optional[
        Literal[
            "Hospital",
            "Medical Centre",
            "Shelter",
            "Relief Centre",
            "Fire Station",
            "Emergency Response Facility",
        ]
    ] = None
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    district_name: Optional[str] = Field(default=None, max_length=120)
    capacity: Optional[int] = Field(default=None, ge=0)
    available_capacity: Optional[int] = Field(default=None, ge=0)
    status: Optional[Literal["Operational", "Limited", "Standby", "Offline"]] = None
    contact_info: Optional[str] = Field(default=None, max_length=200)
    address: Optional[str] = Field(default=None, max_length=300)
    notes: Optional[str] = Field(default=None, max_length=1500)
    data_source: Optional[str] = Field(default=None, max_length=200)


class ResourceOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    resource_code: str
    name: str
    category: str
    latitude: float
    longitude: float
    district_id: Optional[int]
    district_name: str
    capacity: int
    available_capacity: int
    status: str
    contact_info: str
    address: str
    notes: str
    data_source: str
    is_demo_data: bool
    created_at: datetime
    updated_at: datetime


class PaginatedResources(BaseModel):
    items: list[ResourceOut]
    total: int
    page: int
    page_size: int
    total_pages: int


class DistrictOut(BaseModel):
    id: int
    code: str
    name: str
    official_name: Optional[str]
    state: str
    region: str
    centroid_lat: float
    centroid_lon: float
    area_sq_km: float
    population: int
    elevation_m: float
    coastal_exposure: float
    river_basin_exposure: float
    baseline_exposure_index: float
    boundary_source: str
    is_demo_data: bool
    incident_count: int = 0
    active_incident_count: int = 0
    resource_count: int = 0
    latest_risk_score: Optional[float] = None
    latest_risk_level: Optional[str] = None
    geometry: dict[str, Any]


class RiskRuleUpdate(BaseModel):
    weight_frequency: float = Field(..., ge=0.0, le=1.0)
    weight_severity: float = Field(..., ge=0.0, le=1.0)
    weight_recency: float = Field(..., ge=0.0, le=1.0)
    weight_exposure: float = Field(..., ge=0.0, le=1.0)
    weight_environmental: float = Field(..., ge=0.0, le=1.0)
    low_max: float = Field(default=24.0, ge=1.0, le=95.0)
    moderate_max: float = Field(default=44.0, ge=2.0, le=97.0)
    high_max: float = Field(default=69.0, ge=3.0, le=99.0)
    critical_max: float = Field(default=100.0, ge=10.0, le=100.0)
    recency_window_days: int = Field(default=90, ge=7, le=3650)


class RiskRuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    is_active: bool
    weight_frequency: float
    weight_severity: float
    weight_recency: float
    weight_exposure: float
    weight_environmental: float
    low_max: float
    moderate_max: float
    high_max: float
    critical_max: float
    recency_window_days: int
    updated_at: datetime


class ContributingFactor(BaseModel):
    factor: str
    raw_value: Optional[float]
    normalized_score: float
    weight_applied: float
    weighted_contribution: float
    available: bool
    note: str


class RiskAssessmentOut(BaseModel):
    district_id: int
    district_code: str
    district_name: str
    risk_score: float
    risk_level: str
    incident_count: int
    active_incident_count: int
    contributing_factors: list[ContributingFactor]
    data_availability: dict[str, Any]
    explanation: str
    disclaimer: str
    last_calculated_at: datetime


class DatasetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    file_format: str
    target_type: str
    file_size_bytes: int
    total_rows: int
    imported_rows: int
    error_rows: int
    warning_count: int
    status: str
    uploaded_by: str
    is_demo_data: bool
    created_at: datetime
    field_mapping: Optional[dict[str, Any]] = None
    validation_summary: Optional[dict[str, Any]] = None


class DatasetConfirmRequest(BaseModel):
    field_mapping: dict[str, Optional[str]] = Field(default_factory=dict)
    default_category: str = "Other"
    default_severity: str = "Moderate"
    default_status: str = "Active"
    data_source_label: str = "Imported Geographic Dataset"
    mark_as_demo: bool = False


class AuditLogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    action: str
    entity_type: str
    entity_id: Optional[str]
    actor: str
    details: dict[str, Any]
    created_at: datetime
