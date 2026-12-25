import React, { useEffect, useMemo, useRef, useState } from "react";
import L from "leaflet";
import "leaflet.heat";
import {
  Circle,
  GeoJSON,
  MapContainer,
  Marker,
  Popup,
  TileLayer,
  useMap,
  useMapEvents,
} from "react-leaflet";
import { Layers, Radar, Search, Crosshair, ExternalLink } from "lucide-react";
import type { District, EmergencyResource, HotspotCluster, Incident } from "@/types/geoshield";
import { api } from "@/lib/api";
import { severityColor, formatDateTime } from "@/lib/utils";

type BasemapKey = "dark_street" | "osm_street" | "nasa_gibs" | "opentopo";

const BASEMAPS: Record<
  BasemapKey,
  { label: string; kind: string; url: string; attribution: string; maxZoom: number; darkFilter?: boolean }
> = {
  dark_street: {
    label: "Dark Command Street Map",
    kind: "OpenStreetMap Dark Street Cartography",
    url: "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    maxZoom: 19,
    darkFilter: true,
  },
  osm_street: {
    label: "OpenStreetMap Standard",
    kind: "Street Map (ODbL)",
    url: "https://tile.openstreetmap.org/{z}/{x}/{y}.png",
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors',
    maxZoom: 19,
  },
  nasa_gibs: {
    label: "NASA GIBS VIIRS Satellite",
    kind: "Earth Observation Satellite Imagery",
    url: "https://gibs.earthdata.nasa.gov/wmts/epsg3857/best/VIIRS_SNPP_CorrectedReflectance_TrueColor/default/2026-12-20/GoogleMapsCompatible_Level9/{z}/{y}/{x}.jpg",
    attribution: "Imagery courtesy NASA EOSDIS GIBS (VIIRS)",
    maxZoom: 9,
  },
  opentopo: {
    label: "OpenTopoMap Relief",
    kind: "Topographic Map",
    url: "https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png",
    attribution: 'Map data: &copy; OpenStreetMap contributors, SRTM | Style: &copy; OpenTopoMap (CC-BY-SA)',
    maxZoom: 17,
  },
};

function makeIncidentIcon(severity: string, isActive: boolean): L.DivIcon {
  const color = severityColor(severity);
  return L.divIcon({
    className: "",
    iconSize: [18, 18],
    iconAnchor: [9, 9],
    html: `<div class="gs-pulse-marker" style="color:${color}">
      ${isActive ? `<span class="gs-pulse-ring"></span>` : ""}
      <span class="gs-pulse-core" style="background:${color}"></span>
    </div>`,
  });
}

function makeResourceIcon(category: string): L.DivIcon {
  const palette: Record<string, { bg: string; label: string }> = {
    Hospital: { bg: "#10b981", label: "H" },
    "Medical Centre": { bg: "#14b8a6", label: "M" },
    Shelter: { bg: "#3b82f6", label: "S" },
    "Relief Centre": { bg: "#8b5cf6", label: "R" },
    "Fire Station": { bg: "#f97316", label: "F" },
    "Emergency Response Facility": { bg: "#06b6d4", label: "E" },
  };
  const cfg = palette[category] || { bg: "#22d3ee", label: "+" };
  return L.divIcon({
    className: "",
    iconSize: [22, 22],
    iconAnchor: [11, 11],
    html: `<div style="width:22px;height:22px;border-radius:6px;background:${cfg.bg};border:1.5px solid #e2e8f0;color:#020617;font-weight:700;font-size:11px;display:flex;align-items:center;justify-content:center;box-shadow:0 0 10px ${cfg.bg}80;">${cfg.label}</div>`,
  });
}

function districtFillColor(level?: string): string {
  switch (level) {
    case "Critical":
      return "#ef4444";
    case "High":
      return "#f97316";
    case "Moderate":
      return "#eab308";
    default:
      return "#22d3ee";
  }
}

const HeatmapLayer: React.FC<{
  points: Array<{ lat: number; lon: number; intensity: number }>;
  visible: boolean;
}> = ({ points, visible }) => {
  const map = useMap();
  const layerRef = useRef<any>(null);

  useEffect(() => {
    if (layerRef.current) {
      map.removeLayer(layerRef.current);
      layerRef.current = null;
    }
    if (!visible || !points.length) return;
    const heatData = points.map((p) => [p.lat, p.lon, p.intensity]);
    const heatFn = (L as any).heatLayer;
    if (typeof heatFn === "function") {
      layerRef.current = heatFn(heatData, {
        radius: 28,
        blur: 20,
        maxZoom: 12,
        gradient: { 0.25: "#22d3ee", 0.5: "#8b5cf6", 0.75: "#f97316", 1.0: "#ef4444" },
      }).addTo(map);
    }
    return () => {
      if (layerRef.current) {
        map.removeLayer(layerRef.current);
        layerRef.current = null;
      }
    };
  }, [map, points, visible]);

  return null;
};

const MapInteractionBridge: React.FC<{
  flyTarget: { lat: number; lon: number; zoom: number } | null;
  onMouseMoveCoords: (lat: number, lon: number) => void;
  onSelectLocation?: (lat: number, lon: number) => void;
}> = ({ flyTarget, onMouseMoveCoords, onSelectLocation }) => {
  const map = useMap();

  useEffect(() => {
    if (flyTarget) {
      map.flyTo([flyTarget.lat, flyTarget.lon], flyTarget.zoom, { duration: 1.0 });
    }
  }, [flyTarget, map]);

  useMapEvents({
    mousemove(e) {
      onMouseMoveCoords(e.latlng.lat, e.latlng.lng);
    },
    click(e) {
      if (onSelectLocation) {
        onSelectLocation(Number(e.latlng.lat.toFixed(6)), Number(e.latlng.lng.toFixed(6)));
      }
    },
  });

  return null;
};

export interface GeoShieldMapProps {
  districts: District[];
  incidents: Incident[];
  resources: EmergencyResource[];
  clusters?: HotspotCluster[];
  heatmapPoints?: Array<{ lat: number; lon: number; intensity: number }>;
  heightClass?: string;
  compact?: boolean;
  selectableLocation?: { lat: number; lon: number } | null;
  onSelectLocation?: (lat: number, lon: number) => void;
  defaultHeatmap?: boolean;
  defaultClusters?: boolean;
  defaultResources?: boolean;
  usgsEvents?: Array<{
    id: string;
    title: string;
    magnitude: number | null;
    place: string;
    latitude: number;
    longitude: number;
    depth_km: number | null;
  }>;
}

export const GeoShieldMap: React.FC<GeoShieldMapProps> = ({
  districts,
  incidents,
  resources,
  clusters = [],
  heatmapPoints = [],
  heightClass = "h-[600px]",
  compact = false,
  selectableLocation = null,
  onSelectLocation,
  defaultHeatmap = false,
  defaultClusters = true,
  defaultResources = true,
  usgsEvents = [],
}) => {
  const [basemap, setBasemap] = useState<BasemapKey>("dark_street");
  const [showBoundaries, setShowBoundaries] = useState(true);
  const [showRiskZones, setShowRiskZones] = useState(true);
  const [showIncidents, setShowIncidents] = useState(true);
  const [showResources, setShowResources] = useState(defaultResources);
  const [showHeatmap, setShowHeatmap] = useState(defaultHeatmap);
  const [showClusters, setShowClusters] = useState(defaultClusters);
  const [showUsgs, setShowUsgs] = useState(false);
  const [showRadar, setShowRadar] = useState(!compact);
  const [layerDrawerOpen, setLayerDrawerOpen] = useState(!compact);

  const [cursorCoords, setCursorCoords] = useState<{ lat: number; lon: number }>({
    lat: 16.58,
    lon: 81.25,
  });
  const [searchTerm, setSearchTerm] = useState("");
  const [searchResults, setSearchResults] = useState<any[]>([]);
  const [flyTarget, setFlyTarget] = useState<{ lat: number; lon: number; zoom: number } | null>(null);

  const computedHeat = useMemo(() => {
    if (heatmapPoints.length) return heatmapPoints;
    return incidents.map((i) => ({
      lat: i.latitude,
      lon: i.longitude,
      intensity: Math.min(1, 0.2 + i.severity_score * 0.2),
    }));
  }, [heatmapPoints, incidents]);

  const handleSearch = async (q: string) => {
    setSearchTerm(q);
    if (q.trim().length < 2) {
      setSearchResults([]);
      return;
    }
    try {
      const res = await api.geocodeSearch(q);
      setSearchResults(res.results || []);
    } catch {
      setSearchResults([]);
    }
  };

  const activeBasemap = BASEMAPS[basemap];

  return (
    <div className="relative overflow-hidden rounded-xl border border-cyan-400/25 bg-[#060e20] shadow-holo-md">
      {/* Top Map Search & Quick Basemap Strip */}
      {!compact && (
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-cyan-500/20 bg-[#081229]/95 px-3 py-2">
          <div className="relative w-full sm:w-72">
            <Search className="pointer-events-none absolute left-2.5 top-2.5 h-3.5 w-3.5 text-cyan-400" />
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => handleSearch(e.target.value)}
              placeholder="Search district, incident, shelter..."
              className="w-full rounded-lg border border-cyan-500/25 bg-[#050b1a] py-1.5 pl-8 pr-3 text-xs text-slate-100 placeholder:text-slate-500 focus:border-cyan-400 focus:outline-none"
            />
            {searchResults.length > 0 && (
              <div className="absolute left-0 right-0 top-9 z-[1200] max-h-56 overflow-y-auto rounded-lg border border-cyan-500/30 bg-[#08142e] shadow-2xl">
                {searchResults.map((r, i) => (
                  <button
                    key={`${r.type}-${i}`}
                    type="button"
                    onClick={() => {
                      setFlyTarget({ lat: r.latitude, lon: r.longitude, zoom: r.zoom || 11 });
                      setSearchResults([]);
                      setSearchTerm(r.name);
                    }}
                    className="flex w-full items-start justify-between gap-2 border-b border-slate-800/80 px-3 py-2 text-left text-xs hover:bg-cyan-500/15"
                  >
                    <div>
                      <div className="font-medium text-slate-100">{r.name}</div>
                      <div className="text-[11px] text-slate-400">{r.subtitle}</div>
                    </div>
                    <span className="rounded bg-cyan-500/15 px-1.5 py-0.5 text-[10px] text-cyan-300">
                      {r.type}
                    </span>
                  </button>
                ))}
              </div>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-1.5">
            {(Object.keys(BASEMAPS) as BasemapKey[]).map((key) => (
              <button
                key={key}
                type="button"
                onClick={() => setBasemap(key)}
                className={`rounded-md px-2.5 py-1 text-[11px] font-medium transition ${
                  basemap === key
                    ? "border border-cyan-400/60 bg-cyan-500/20 text-cyan-200"
                    : "border border-slate-700/70 bg-slate-900/70 text-slate-400 hover:text-slate-200"
                }`}
              >
                {BASEMAPS[key].label}
              </button>
            ))}
            <button
              type="button"
              onClick={() => setShowRadar((s) => !s)}
              title="Toggle Holographic Radar Overlay"
              className={`inline-flex items-center gap-1 rounded-md border px-2 py-1 text-[11px] ${
                showRadar
                  ? "border-teal-400/50 bg-teal-500/15 text-teal-200"
                  : "border-slate-700 bg-slate-900/60 text-slate-400"
              }`}
            >
              <Radar className="h-3.5 w-3.5" />
              Radar
            </button>
            <button
              type="button"
              onClick={() => setLayerDrawerOpen((s) => !s)}
              className="inline-flex items-center gap-1 rounded-md border border-cyan-500/35 bg-cyan-500/10 px-2.5 py-1 text-[11px] font-medium text-cyan-200 hover:bg-cyan-500/20"
            >
              <Layers className="h-3.5 w-3.5" />
              Layers
            </button>
            <a
              href={api.getFoliumMapUrl()}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 rounded-md border border-violet-500/35 bg-violet-500/15 px-2.5 py-1 text-[11px] font-medium text-violet-200 hover:bg-violet-500/25"
            >
              Folium
              <ExternalLink className="h-3 w-3" />
            </a>
          </div>
        </div>
      )}

      {/* Map Canvas Container */}
      <div className={`relative w-full ${heightClass} ${activeBasemap.darkFilter ? "gs-dark-osm-map" : ""}`}>
        <MapContainer
          center={[16.62, 81.25]}
          zoom={8}
          scrollWheelZoom
          className="h-full w-full z-0"
        >
          <TileLayer
            key={basemap}
            url={activeBasemap.url}
            attribution={activeBasemap.attribution}
            maxZoom={activeBasemap.maxZoom}
          />

          <MapInteractionBridge
            flyTarget={flyTarget}
            onMouseMoveCoords={(lat, lon) => setCursorCoords({ lat, lon })}
            onSelectLocation={onSelectLocation}
          />

          {/* District Holographic Boundaries & Risk Zones */}
          {showBoundaries &&
            districts.map((d) => {
              const fill = districtFillColor(d.latest_risk_level);
              return (
                <GeoJSON
                  key={`dist-${d.id}-${d.latest_risk_level}-${showRiskZones}`}
                  data={
                    {
                      type: "Feature",
                      properties: d,
                      geometry: d.geometry,
                    } as any
                  }
                  style={{
                    color: showRiskZones ? fill : "#22d3ee",
                    weight: 1.8,
                    dashArray: showRiskZones ? undefined : "4 4",
                    fillColor: showRiskZones ? fill : "#0891b2",
                    fillOpacity: showRiskZones ? 0.19 : 0.07,
                  }}
                >
                  <Popup>
                    <div className="min-w-[200px] space-y-1 text-xs">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-cyan-200">{d.name}</span>
                        <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-cyan-300">
                          {d.code}
                        </span>
                      </div>
                      <div className="text-[11px] text-slate-400">{d.official_name}</div>
                      <div className="mt-1 grid grid-cols-2 gap-1.5 border-t border-slate-700/70 pt-1.5">
                        <div>
                          <div className="text-[10px] text-slate-400">Risk Score</div>
                          <div className="font-mono font-semibold text-slate-100">
                            {d.latest_risk_score?.toFixed(1)} ({d.latest_risk_level})
                          </div>
                        </div>
                        <div>
                          <div className="text-[10px] text-slate-400">Incidents / Active</div>
                          <div className="font-mono font-semibold text-slate-100">
                            {d.incident_count} / {d.active_incident_count}
                          </div>
                        </div>
                        <div>
                          <div className="text-[10px] text-slate-400">Resources</div>
                          <div className="font-mono text-teal-300">{d.resource_count} facilities</div>
                        </div>
                        <div>
                          <div className="text-[10px] text-slate-400">Elevation</div>
                          <div className="font-mono text-slate-200">{d.elevation_m} m</div>
                        </div>
                      </div>
                    </div>
                  </Popup>
                </GeoJSON>
              );
            })}

          {/* Smooth Heatmap Layer */}
          <HeatmapLayer points={computedHeat} visible={showHeatmap} />

          {/* DBSCAN Hotspot Clusters */}
          {showClusters &&
            clusters.map((c) => (
              <Circle
                key={c.cluster_id}
                center={[c.center_lat, c.center_lon]}
                radius={Math.max(c.radius_km * 1000, 6500)}
                pathOptions={{
                  color: "#a78bfa",
                  fillColor: "#8b5cf6",
                  fillOpacity: 0.16,
                  weight: 2,
                  dashArray: "6 5",
                }}
              >
                <Popup>
                  <div className="space-y-1 text-xs">
                    <div className="font-semibold text-violet-300">
                      Hotspot Cluster {c.cluster_id} — {c.primary_district}
                    </div>
                    <div>
                      Incidents: <span className="font-mono font-semibold">{c.incident_count}</span> |
                      Dominant: <span className="text-cyan-300">{c.dominant_category}</span>
                    </div>
                    <div className="font-mono text-[11px] text-slate-400">
                      Centre: {c.center_lat.toFixed(4)}, {c.center_lon.toFixed(4)} | Radius: {c.radius_km} km
                    </div>
                    <div className="text-[10px] text-amber-300/90">
                      Historical spatial concentration only; not a forecast.
                    </div>
                  </div>
                </Popup>
              </Circle>
            ))}

          {/* Incident Markers */}
          {showIncidents &&
            incidents.map((inc) => (
              <Marker
                key={`inc-${inc.id}`}
                position={[inc.latitude, inc.longitude]}
                icon={makeIncidentIcon(
                  inc.severity,
                  inc.status === "Active" || inc.severity === "Critical"
                )}
              >
                <Popup>
                  <div className="max-w-[250px] space-y-1.5 text-xs">
                    <div className="flex items-start justify-between gap-2">
                      <span className="font-semibold text-slate-100">{inc.name}</span>
                    </div>
                    <div className="flex flex-wrap gap-1">
                      <span className="rounded bg-cyan-500/20 px-1.5 py-0.5 text-[10px] text-cyan-200">
                        {inc.category}
                      </span>
                      <span
                        className="rounded px-1.5 py-0.5 text-[10px] font-semibold"
                        style={{
                          background: `${severityColor(inc.severity)}25`,
                          color: severityColor(inc.severity),
                        }}
                      >
                        {inc.severity}
                      </span>
                      <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-300">
                        {inc.status}
                      </span>
                      {inc.is_demo_data && (
                        <span className="rounded bg-amber-500/20 px-1.5 py-0.5 text-[10px] text-amber-300">
                          DEMO DATA
                        </span>
                      )}
                    </div>
                    <p className="text-[11px] text-slate-300">{inc.description}</p>
                    <div className="border-t border-slate-700/70 pt-1 font-mono text-[10px] text-slate-400">
                      <div>
                        District: {inc.district_name} | {inc.incident_code}
                      </div>
                      <div>
                        Coords: {inc.latitude.toFixed(4)}°N, {inc.longitude.toFixed(4)}°E
                      </div>
                      <div>Recorded: {formatDateTime(inc.occurred_at)}</div>
                    </div>
                  </div>
                </Popup>
              </Marker>
            ))}

          {/* Emergency Resource Markers */}
          {showResources &&
            resources.map((res) => (
              <Marker
                key={`res-${res.id}`}
                position={[res.latitude, res.longitude]}
                icon={makeResourceIcon(res.category)}
              >
                <Popup>
                  <div className="max-w-[240px] space-y-1 text-xs">
                    <div className="font-semibold text-teal-200">{res.name}</div>
                    <div className="flex flex-wrap gap-1">
                      <span className="rounded bg-teal-500/20 px-1.5 py-0.5 text-[10px] text-teal-200">
                        {res.category}
                      </span>
                      <span className="rounded bg-slate-800 px-1.5 py-0.5 text-[10px] text-slate-300">
                        {res.status}
                      </span>
                      {res.is_demo_data && (
                        <span className="rounded bg-amber-500/20 px-1.5 py-0.5 text-[10px] text-amber-300">
                          DEMO DATA
                        </span>
                      )}
                    </div>
                    <div className="text-[11px] text-slate-300">
                      Capacity: <span className="font-mono">{res.available_capacity}</span> /{" "}
                      <span className="font-mono">{res.capacity}</span> available
                    </div>
                    <div className="text-[11px] text-slate-400">Contact: {res.contact_info}</div>
                    <div className="font-mono text-[10px] text-slate-400">
                      {res.district_name} • {res.latitude.toFixed(4)}, {res.longitude.toFixed(4)}
                    </div>
                  </div>
                </Popup>
              </Marker>
            ))}

          {/* Optional Live USGS Seismic Overlay */}
          {showUsgs &&
            usgsEvents.map((ev) => (
              <Circle
                key={`usgs-${ev.id}`}
                center={[ev.latitude, ev.longitude]}
                radius={Math.max(12000, (ev.magnitude || 2) * 8000)}
                pathOptions={{ color: "#38bdf8", fillColor: "#0284c7", fillOpacity: 0.25, weight: 1.5 }}
              >
                <Popup>
                  <div className="text-xs">
                    <div className="font-semibold text-cyan-300">{ev.title}</div>
                    <div>Magnitude: M{ev.magnitude ?? "—"} | Depth: {ev.depth_km ?? "—"} km</div>
                    <div className="text-[10px] text-slate-400">Source: Live USGS GeoJSON Feed</div>
                  </div>
                </Popup>
              </Circle>
            ))}

          {/* User-picked Coordinate Pin */}
          {selectableLocation && (
            <Circle
              center={[selectableLocation.lat, selectableLocation.lon]}
              radius={2500}
              pathOptions={{ color: "#22d3ee", fillColor: "#22d3ee", fillOpacity: 0.35, weight: 2 }}
            />
          )}
        </MapContainer>

        {/* Subtle Animated Radar Sweep Corner Indicator */}
        {showRadar && (
          <div className="pointer-events-none absolute right-3 top-3 z-[400] flex items-center gap-2 rounded-lg border border-cyan-500/25 bg-[#060e20]/80 px-2.5 py-1.5 backdrop-blur-md">
            <div className="relative h-6 w-6 rounded-full border border-cyan-400/40 bg-cyan-500/5">
              <div className="absolute inset-0 rounded-full border-t-2 border-cyan-400/80 animate-radar-spin" />
              <div className="absolute left-1/2 top-1/2 h-1.5 w-1.5 -translate-x-1/2 -translate-y-1/2 rounded-full bg-cyan-400" />
            </div>
            <div className="text-[10px] leading-tight">
              <div className="font-semibold tracking-wider text-cyan-300">GIS TELEMETRY</div>
              <div className="text-slate-400">{activeBasemap.kind}</div>
            </div>
          </div>
        )}

        {/* Layer Control Panel */}
        {!compact && layerDrawerOpen && (
          <div className="absolute left-3 top-3 z-[500] w-56 rounded-xl border border-cyan-400/25 bg-[#071128]/90 p-3 text-xs backdrop-blur-md shadow-xl">
            <div className="mb-2 flex items-center justify-between border-b border-slate-700/70 pb-1.5 font-semibold text-cyan-200">
              <span>GIS Layer Controls</span>
              <span className="font-mono text-[10px] text-slate-400">WGS84</span>
            </div>
            <div className="space-y-1.5">
              {[
                { label: "District Boundaries", state: showBoundaries, set: setShowBoundaries },
                { label: "Risk Zone Shading", state: showRiskZones, set: setShowRiskZones },
                { label: `Incidents (${incidents.length})`, state: showIncidents, set: setShowIncidents },
                { label: `Emergency Resources (${resources.length})`, state: showResources, set: setShowResources },
                { label: "Intensity Heatmap", state: showHeatmap, set: setShowHeatmap },
                { label: `DBSCAN Hotspots (${clusters.length})`, state: showClusters, set: setShowClusters },
                { label: `USGS Live Seismic (${usgsEvents.length})`, state: showUsgs, set: setShowUsgs },
              ].map((item) => (
                <label
                  key={item.label}
                  className="flex cursor-pointer items-center justify-between rounded px-1.5 py-1 hover:bg-cyan-500/10"
                >
                  <span className="text-slate-200">{item.label}</span>
                  <input
                    type="checkbox"
                    checked={item.state}
                    onChange={(e) => item.set(e.target.checked)}
                    className="h-3.5 w-3.5 accent-cyan-400"
                  />
                </label>
              ))}
            </div>

            {/* Compact Legend */}
            <div className="mt-3 border-t border-slate-700/70 pt-2">
              <div className="mb-1 text-[10px] font-semibold uppercase tracking-wider text-slate-400">
                Severity & Risk Legend
              </div>
              <div className="grid grid-cols-2 gap-1 text-[10px]">
                {[
                  { name: "Critical", color: "#ef4444" },
                  { name: "High", color: "#f97316" },
                  { name: "Moderate", color: "#eab308" },
                  { name: "Low", color: "#22d3ee" },
                ].map((l) => (
                  <div key={l.name} className="flex items-center gap-1.5">
                    <span className="h-2.5 w-2.5 rounded-full" style={{ background: l.color }} />
                    <span className="text-slate-300">{l.name}</span>
                  </div>
                ))}
              </div>
              <div className="mt-1.5 flex flex-wrap gap-1.5 text-[10px] text-slate-400">
                <span>[H] Hospital</span>
                <span>[S] Shelter</span>
                <span>[R] Relief</span>
                <span>[F] Fire</span>
              </div>
            </div>
          </div>
        )}

        {/* Bottom Coordinate Telemetry Readout */}
        <div className="pointer-events-none absolute bottom-3 left-3 z-[400] flex items-center gap-3 rounded-lg border border-cyan-500/25 bg-[#060e20]/85 px-3 py-1 font-mono text-[11px] text-cyan-200 backdrop-blur-md">
          <Crosshair className="h-3.5 w-3.5 text-cyan-400" />
          <span>LAT {cursorCoords.lat.toFixed(4)}°N</span>
          <span>LON {cursorCoords.lon.toFixed(4)}°E</span>
          {onSelectLocation && (
            <span className="text-teal-300">• Click map to select coordinates</span>
          )}
        </div>
      </div>
    </div>
  );
};
