import React, { useCallback, useEffect, useState } from "react";
import { AlertCircle, Radar, RefreshCw } from "lucide-react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "@/lib/api";
import type { District, HotspotAnalysisResponse, Incident } from "@/types/geoshield";
import { Badge, Button, Card, SectionHeader } from "@/components/ui/primitives";
import { GeoShieldMap } from "@/components/map/GeoShieldMap";

export const HotspotAnalysisPage: React.FC = () => {
  const [data, setData] = useState<HotspotAnalysisResponse | null>(null);
  const [districts, setDistricts] = useState<District[]>([]);
  const [incidents, setIncidents] = useState<Incident[]>([]);

  const [epsKm, setEpsKm] = useState(28);
  const [minSamples, setMinSamples] = useState(2);
  const [category, setCategory] = useState("All");
  const [district, setDistrict] = useState("All");
  const [loading, setLoading] = useState(true);

  const runAnalysis = useCallback(async () => {
    setLoading(true);
    try {
      const [hsRes, distRes, incRes] = await Promise.all([
        api.getHotspots({ eps_km: epsKm, min_samples: minSamples, category, district }),
        api.getDistricts(),
        api.getIncidents({ category, district, page_size: 300 }),
      ]);
      setData(hsRes);
      setDistricts(distRes);
      setIncidents(incRes.items || []);
    } finally {
      setLoading(false);
    }
  }, [epsKm, minSamples, category, district]);

  useEffect(() => {
    runAnalysis();
  }, [runAnalysis]);

  return (
    <div className="space-y-5">
      <SectionHeader
        title="Geographic Hotspot & DBSCAN Cluster Analysis"
        subtitle="Spherical Haversine DBSCAN clustering, incident density heatmaps, district concentration metrics, and 30-day trend comparisons"
        action={
          <Button size="sm" onClick={runAnalysis} disabled={loading}>
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            Re-Run DBSCAN
          </Button>
        }
      />

      <div className="flex items-start gap-2.5 rounded-xl border border-violet-500/35 bg-violet-500/10 p-3.5 text-xs text-violet-100">
        <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-violet-300" />
        <div>
          <strong>Interpretive Caveat:</strong>{" "}
          {data?.disclaimer ||
            "Historical spatial clusters do not automatically predict future disasters."}
        </div>
      </div>

      {/* DBSCAN Parameters Controls */}
      <Card className="p-4">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-5">
          <div>
            <label className="mb-1 block text-xs text-slate-300">
              Search Radius (eps): <strong className="font-mono text-cyan-300">{epsKm} km</strong>
            </label>
            <input
              type="range"
              min={5}
              max={80}
              step={1}
              value={epsKm}
              onChange={(e) => setEpsKm(Number(e.target.value))}
              className="w-full accent-cyan-400"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-300">
              Min Points / Cluster: <strong className="font-mono text-cyan-300">{minSamples}</strong>
            </label>
            <input
              type="range"
              min={2}
              max={8}
              step={1}
              value={minSamples}
              onChange={(e) => setMinSamples(Number(e.target.value))}
              className="w-full accent-violet-400"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-300">Hazard Category</label>
            <select value={category} onChange={(e) => setCategory(e.target.value)} className="holo-select w-full">
              {["All", "Flood", "Cyclone", "Landslide", "Drought", "Earthquake", "Fire", "Other"].map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-300">District Filter</label>
            <select value={district} onChange={(e) => setDistrict(e.target.value)} className="holo-select w-full">
              <option value="All">All Districts</option>
              {districts.map((d) => <option key={d.id} value={d.name}>{d.name}</option>)}
            </select>
          </div>
          <div className="flex flex-col justify-center rounded-lg border border-cyan-500/20 bg-[#060e20] px-3 py-2 text-xs">
            <div className="text-slate-400">30-Day Comparison</div>
            <div className="mt-0.5 font-mono text-sm font-bold text-cyan-300">
              {data?.time_comparison?.recent_30d ?? 0} vs {data?.time_comparison?.prior_30d ?? 0}{" "}
              <span className="text-[11px] text-slate-400">
                ({data?.time_comparison?.percent_change ?? 0}%)
              </span>
            </div>
          </div>
        </div>
      </Card>

      {/* Hotspot Map with Heatmap + Cluster Rings Enabled by Default */}
      <GeoShieldMap
        districts={districts}
        incidents={incidents}
        resources={[]}
        clusters={data?.clusters || []}
        heatmapPoints={data?.heatmap_points || []}
        heightClass="h-[480px]"
        defaultHeatmap
        defaultClusters
        defaultResources={false}
      />

      {/* Cluster Summaries + District Density Chart */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-3">
        <Card className="xl:col-span-2">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="font-display text-base font-semibold text-slate-100">
              Identified DBSCAN Clusters ({data?.cluster_count ?? 0})
            </h2>
            <Badge variant="neutral">Noise / Isolated Points: {data?.noise_points ?? 0}</Badge>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400">
                  <th className="py-2">Cluster ID</th>
                  <th className="py-2">District(s)</th>
                  <th className="py-2 text-center">Incidents</th>
                  <th className="py-2">Dominant Category</th>
                  <th className="py-2">Geographic Centre</th>
                  <th className="py-2">Severity Mix</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {(data?.clusters || []).map((c) => (
                  <tr key={c.cluster_id} className="hover:bg-violet-500/5">
                    <td className="py-2.5 font-mono font-semibold text-violet-300">
                      <span className="inline-flex items-center gap-1">
                        <Radar className="h-3.5 w-3.5" /> {c.cluster_id}
                      </span>
                    </td>
                    <td className="py-2.5 text-slate-200">{c.districts_involved.join(", ")}</td>
                    <td className="py-2.5 text-center font-mono font-bold text-cyan-300">
                      {c.incident_count}
                    </td>
                    <td className="py-2.5">
                      <Badge variant="cyan">{c.dominant_category}</Badge>
                    </td>
                    <td className="py-2.5 font-mono text-[11px] text-slate-400">
                      {c.center_lat.toFixed(4)}, {c.center_lon.toFixed(4)}
                      <div className="text-[10px]">Radius ≈ {c.radius_km} km</div>
                    </td>
                    <td className="py-2.5 font-mono text-[11px]">
                      <span className="text-red-300">C:{c.risk_distribution.Critical}</span>{" "}
                      <span className="text-orange-300">H:{c.risk_distribution.High}</span>{" "}
                      <span className="text-amber-300">M:{c.risk_distribution.Moderate}</span>{" "}
                      <span className="text-cyan-300">L:{c.risk_distribution.Low}</span>
                    </td>
                  </tr>
                ))}
                {!(data?.clusters || []).length && (
                  <tr>
                    <td colSpan={6} className="py-8 text-center text-slate-400">
                      No clusters found for eps={epsKm} km and min_samples={minSamples}. Try increasing radius.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </Card>

        <Card>
          <h2 className="font-display text-base font-semibold text-slate-100">
            District Concentration Density
          </h2>
          <p className="mb-3 text-xs text-slate-400">Incidents per 1,000 km² of district area</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data?.district_concentrations || []} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis type="number" stroke="#94a3b8" fontSize={11} />
                <YAxis dataKey="district_name" type="category" stroke="#cbd5e1" fontSize={11} width={96} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#071127",
                    border: "1px solid rgba(139,92,246,0.4)",
                    borderRadius: 8,
                    fontSize: 12,
                  }}
                />
                <Bar dataKey="density_per_1000_sq_km" name="Incidents / 1000 km²" fill="#8b5cf6" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>
    </div>
  );
};
