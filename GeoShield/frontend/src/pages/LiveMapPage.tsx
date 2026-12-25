import React, { useCallback, useEffect, useState } from "react";
import { Filter, Plus, RefreshCw, Satellite } from "lucide-react";
import { api } from "@/lib/api";
import type { District, EmergencyResource, HotspotCluster, Incident } from "@/types/geoshield";
import { Badge, Button, Card, DemoDataBanner, SectionHeader } from "@/components/ui/primitives";
import { GeoShieldMap } from "@/components/map/GeoShieldMap";

export const LiveMapPage: React.FC<{
  onQuickRegisterAtCoord: (lat: number, lon: number) => void;
}> = ({ onQuickRegisterAtCoord }) => {
  const [districts, setDistricts] = useState<District[]>([]);
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [resources, setResources] = useState<EmergencyResource[]>([]);
  const [clusters, setClusters] = useState<HotspotCluster[]>([]);
  const [heatmapPoints, setHeatmapPoints] = useState<any[]>([]);
  const [usgs, setUsgs] = useState<any>(null);

  const [districtFilter, setDistrictFilter] = useState("All");
  const [categoryFilter, setCategoryFilter] = useState("All");
  const [severityFilter, setSeverityFilter] = useState("All");
  const [statusFilter, setStatusFilter] = useState("All");
  const [pickedCoord, setPickedCoord] = useState<{ lat: number; lon: number } | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchAll = useCallback(async () => {
    setLoading(true);
    try {
      const [distRes, incRes, resRes, hsRes] = await Promise.all([
        api.getDistricts(),
        api.getIncidents({
          district: districtFilter,
          category: categoryFilter,
          severity: severityFilter,
          status: statusFilter,
          page_size: 300,
        }),
        api.getResources({ district: districtFilter, page_size: 200 }),
        api.getHotspots({ district: districtFilter, category: categoryFilter }),
      ]);
      setDistricts(distRes);
      setIncidents(incRes.items || []);
      setResources(resRes.items || []);
      setClusters(hsRes.clusters || []);
      setHeatmapPoints(hsRes.heatmap_points || []);
    } finally {
      setLoading(false);
    }
  }, [districtFilter, categoryFilter, severityFilter, statusFilter]);

  useEffect(() => {
    fetchAll();
  }, [fetchAll]);

  const loadUsgs = async () => {
    try {
      const data = await api.getUsgsEarthquakes();
      setUsgs(data);
    } catch {
      setUsgs({ live_status: "offline_fallback", events: [], message: "USGS feed unreachable." });
    }
  };

  useEffect(() => {
    loadUsgs();
  }, []);

  return (
    <div className="space-y-4">
      <SectionHeader
        title="Live Interactive GIS Command Map"
        subtitle="Multi-layer geospatial visualization with OpenStreetMap, NASA GIBS satellite imagery, district boundaries, heatmaps, DBSCAN clusters, and emergency facilities"
        action={
          <>
            <Button variant="secondary" size="sm" onClick={fetchAll}>
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
              Sync Layers
            </Button>
            {pickedCoord && (
              <Button
                size="sm"
                onClick={() => onQuickRegisterAtCoord(pickedCoord.lat, pickedCoord.lon)}
              >
                <Plus className="h-3.5 w-3.5" />
                Register Incident at ({pickedCoord.lat.toFixed(3)}, {pickedCoord.lon.toFixed(3)})
              </Button>
            )}
          </>
        }
      />

      <DemoDataBanner />

      {/* Spatial Filter Strip */}
      <Card className="p-3.5">
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex items-center gap-1.5 text-xs font-semibold text-cyan-300">
            <Filter className="h-3.5 w-3.5" />
            Spatial Filters:
          </div>
          <select
            value={districtFilter}
            onChange={(e) => setDistrictFilter(e.target.value)}
            className="holo-select text-xs"
          >
            <option value="All">All Districts ({districts.length})</option>
            {districts.map((d) => (
              <option key={d.id} value={d.name}>
                {d.name}
              </option>
            ))}
          </select>
          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="holo-select text-xs"
          >
            {["All", "Flood", "Cyclone", "Landslide", "Drought", "Earthquake", "Fire", "Other"].map(
              (c) => (
                <option key={c} value={c}>
                  {c === "All" ? "All Categories" : c}
                </option>
              )
            )}
          </select>
          <select
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="holo-select text-xs"
          >
            {["All", "Critical", "High", "Moderate", "Low"].map((s) => (
              <option key={s} value={s}>
                {s === "All" ? "All Severities" : s}
              </option>
            ))}
          </select>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="holo-select text-xs"
          >
            {["All", "Active", "Monitoring", "Contained", "Resolved"].map((s) => (
              <option key={s} value={s}>
                {s === "All" ? "All Statuses" : s}
              </option>
            ))}
          </select>

          <div className="ml-auto flex items-center gap-2 text-xs">
            <Badge variant="cyan">{incidents.length} Incidents</Badge>
            <Badge variant="violet">{clusters.length} Clusters</Badge>
            {usgs && (
              <Badge variant={usgs.live_status === "connected" ? "cyan" : "neutral"}>
                <Satellite className="h-3 w-3" />
                USGS: {usgs.live_status === "connected" ? `${usgs.count} Live` : "Local Fallback"}
              </Badge>
            )}
          </div>
        </div>
      </Card>

      <GeoShieldMap
        districts={districts}
        incidents={incidents}
        resources={resources}
        clusters={clusters}
        heatmapPoints={heatmapPoints}
        heightClass="h-[620px]"
        selectableLocation={pickedCoord}
        onSelectLocation={(lat, lon) => setPickedCoord({ lat, lon })}
        usgsEvents={usgs?.events || []}
      />
    </div>
  );
};
