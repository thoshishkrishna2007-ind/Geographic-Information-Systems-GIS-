const API_BASE =
  (import.meta as any).env?.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1";

function buildQuery(params: Record<string, string | number | undefined | null>): string {
  const qs = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== "" && v !== "All") {
      qs.set(k, String(v));
    }
  });
  const str = qs.toString();
  return str ? `?${str}` : "";
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      ...(init?.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(init?.headers || {}),
    },
    ...init,
  });
  if (!res.ok) {
    let detail = `HTTP ${res.status}`;
    try {
      const errJson = await res.json();
      detail = errJson.detail || JSON.stringify(errJson);
    } catch {
      detail = await res.text();
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export const api = {
  baseUrl: API_BASE,

  getHealth: () => request<any>("/health"),
  getDashboardSummary: () => request<any>("/dashboard/summary"),
  getDistricts: () => request<any[]>("/districts"),

  // Incidents
  getIncidents: (params: Record<string, any> = {}) =>
    request<any>(`/incidents${buildQuery(params)}`),
  createIncident: (payload: Record<string, any>) =>
    request<any>("/incidents", { method: "POST", body: JSON.stringify(payload) }),
  updateIncident: (id: number, payload: Record<string, any>) =>
    request<any>(`/incidents/${id}`, { method: "PUT", body: JSON.stringify(payload) }),
  deleteIncident: (id: number) =>
    request<any>(`/incidents/${id}`, { method: "DELETE" }),

  // Emergency Resources
  getResources: (params: Record<string, any> = {}) =>
    request<any>(`/resources${buildQuery(params)}`),
  createResource: (payload: Record<string, any>) =>
    request<any>("/resources", { method: "POST", body: JSON.stringify(payload) }),
  updateResource: (id: number, payload: Record<string, any>) =>
    request<any>(`/resources/${id}`, { method: "PUT", body: JSON.stringify(payload) }),
  deleteResource: (id: number) =>
    request<any>(`/resources/${id}`, { method: "DELETE" }),

  // Risk Intelligence
  getRiskAssessments: () => request<any>("/risk/assessments"),
  recalculateRisks: () => request<any>("/risk/calculate", { method: "POST" }),
  updateRiskRules: (payload: Record<string, any>) =>
    request<any>("/risk/rules", { method: "PUT", body: JSON.stringify(payload) }),

  // Hotspots
  getHotspots: (params: Record<string, any> = {}) =>
    request<any>(`/hotspots${buildQuery(params)}`),

  // Datasets Import
  uploadDataset: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return request<any>("/datasets/upload", { method: "POST", body: fd });
  },
  confirmDataset: (id: number, payload: Record<string, any>) =>
    request<any>(`/datasets/${id}/confirm`, { method: "POST", body: JSON.stringify(payload) }),
  getDatasets: () => request<any[]>("/datasets"),

  // Analytics & Exports
  getAnalytics: (params: Record<string, any> = {}) =>
    request<any>(`/analytics${buildQuery(params)}`),
  getExportUrl: (type: "csv" | "excel" | "pdf", params: Record<string, any> = {}) =>
    `${API_BASE}/reports/export/${type}${buildQuery(params)}`,
  getFoliumMapUrl: () => `${API_BASE}/map/folium`,

  // Data Sources & Search
  getDataSources: () => request<any>("/datasources"),
  getUsgsEarthquakes: () => request<any>("/datasources/usgs-earthquakes"),
  geocodeSearch: (q: string) => request<any>(`/datasources/geocode${buildQuery({ q })}`),

  // Settings
  getAuditLogs: (limit = 40) => request<any[]>(`/settings/audit-logs?limit=${limit}`),
  reseedDemo: () => request<any>("/settings/reseed-demo", { method: "POST" }),
};
