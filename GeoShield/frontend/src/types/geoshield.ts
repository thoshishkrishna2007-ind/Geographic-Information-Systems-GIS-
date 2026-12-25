export type IncidentCategory =
  | "Flood"
  | "Cyclone"
  | "Landslide"
  | "Drought"
  | "Earthquake"
  | "Fire"
  | "Other";

export type SeverityLevel = "Low" | "Moderate" | "High" | "Critical";
export type IncidentStatus = "Active" | "Monitoring" | "Contained" | "Resolved";
export type ResourceCategory =
  | "Hospital"
  | "Medical Centre"
  | "Shelter"
  | "Relief Centre"
  | "Fire Station"
  | "Emergency Response Facility";
export type ResourceStatus = "Operational" | "Limited" | "Standby" | "Offline";

export interface Incident {
  id: number;
  incident_code: string;
  name: string;
  category: IncidentCategory;
  latitude: number;
  longitude: number;
  district_id: number | null;
  district_name: string;
  occurred_at: string;
  severity: SeverityLevel;
  severity_score: number;
  status: IncidentStatus;
  description: string;
  data_source: string;
  affected_population: number;
  is_demo_data: boolean;
  dataset_id: number | null;
  geom_wkt: string | null;
  created_at: string;
  updated_at: string;
}

export interface EmergencyResource {
  id: number;
  resource_code: string;
  name: string;
  category: ResourceCategory;
  latitude: number;
  longitude: number;
  district_id: number | null;
  district_name: string;
  capacity: number;
  available_capacity: number;
  status: ResourceStatus;
  contact_info: string;
  address: string;
  notes: string;
  data_source: string;
  is_demo_data: boolean;
  created_at: string;
  updated_at: string;
}

export interface District {
  id: number;
  code: string;
  name: string;
  official_name: string | null;
  state: string;
  region: string;
  centroid_lat: number;
  centroid_lon: number;
  area_sq_km: number;
  population: number;
  elevation_m: number;
  coastal_exposure: number;
  river_basin_exposure: number;
  baseline_exposure_index: number;
  boundary_source: string;
  is_demo_data: boolean;
  incident_count: number;
  active_incident_count: number;
  resource_count: number;
  latest_risk_score: number;
  latest_risk_level: string;
  geometry: {
    type: string;
    coordinates: any;
  };
}

export interface ContributingFactor {
  factor: string;
  raw_value: number | null;
  normalized_score: number;
  weight_applied: number;
  weighted_contribution: number;
  available: boolean;
  note: string;
}

export interface RiskAssessment {
  district_id: number;
  district_code: string;
  district_name: string;
  risk_score: number;
  risk_level: SeverityLevel;
  incident_count: number;
  active_incident_count: number;
  contributing_factors: ContributingFactor[];
  data_availability: {
    historical_incidents_available: boolean;
    geographic_exposure_available: boolean;
    environmental_telemetry_available: boolean;
    available_factor_count: number;
    total_factor_count: number;
    contains_demo_records: boolean;
  };
  explanation: string;
  disclaimer: string;
  last_calculated_at: string;
}

export interface RiskRule {
  id: number;
  name: string;
  description: string;
  is_active: boolean;
  weight_frequency: number;
  weight_severity: number;
  weight_recency: number;
  weight_exposure: number;
  weight_environmental: number;
  low_max: number;
  moderate_max: number;
  high_max: number;
  critical_max: number;
  recency_window_days: number;
  updated_at: string;
}

export interface HotspotCluster {
  cluster_id: string;
  numeric_id: number;
  incident_count: number;
  dominant_category: string;
  primary_district: string;
  districts_involved: string[];
  center_lat: number;
  center_lon: number;
  radius_km: number;
  density_index: number;
  average_severity_score: number;
  risk_distribution: Record<string, number>;
  category_breakdown: Record<string, number>;
  incident_ids: number[];
}

export interface HotspotAnalysisResponse {
  parameters: {
    algorithm: string;
    eps_km: number;
    min_samples: number;
    category_filter: string;
    district_filter: string;
    days_window: number | null;
  };
  total_incidents_analyzed: number;
  cluster_count: number;
  noise_points: number;
  clusters: HotspotCluster[];
  heatmap_points: Array<{
    lat: number;
    lon: number;
    intensity: number;
    category: string;
    severity: string;
  }>;
  district_concentrations: Array<{
    district_name: string;
    incident_count: number;
    critical_count: number;
    area_sq_km: number;
    density_per_1000_sq_km: number;
  }>;
  time_comparison: {
    recent_30d: number;
    prior_30d: number;
    percent_change: number;
  };
  disclaimer: string;
}

export interface DatasetHistoryItem {
  id: number;
  filename: string;
  file_format: string;
  target_type: string;
  file_size_bytes: number;
  total_rows: number;
  imported_rows: number;
  error_rows: number;
  warning_count: number;
  status: string;
  uploaded_by: string;
  is_demo_data: boolean;
  created_at: string;
  field_mapping: Record<string, string | null> | null;
  validation_summary: Record<string, any> | null;
}

export interface DataSourceInfo {
  id: string;
  name: string;
  category: string;
  license: string;
  attribution: string;
  url: string;
  integration_mode: string;
  credentials_required: boolean;
  local_fallback: string;
  usage_policy: string;
}
