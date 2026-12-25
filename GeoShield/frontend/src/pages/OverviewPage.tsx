import React, { useEffect, useState } from "react";
import {
  Activity,
  AlertTriangle,
  Building2,
  Flame,
  MapPin,
  Radar,
  RefreshCw,
  ShieldAlert,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "@/lib/api";
import type { District, EmergencyResource, Incident } from "@/types/geoshield";
import { Badge, Button, Card, DemoDataBanner, SectionHeader } from "@/components/ui/primitives";
import { GeoShieldMap } from "@/components/map/GeoShieldMap";
import { formatDateTime, riskBadgeClass, statusBadgeClass } from "@/lib/utils";

const RISK_COLORS: Record<string, string> = {
  Critical: "#ef4444",
  High: "#f97316",
  Moderate: "#eab308",
  Low: "#22d3ee",
};

export const OverviewPage: React.FC<{ onNavigate: (tab: string) => void }> = ({ onNavigate }) => {
  const [summary, setSummary] = useState<any>(null);
  const [districts, setDistricts] = useState<District[]>([]);
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [resources, setResources] = useState<EmergencyResource[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [sumRes, distRes, incRes, resRes] = await Promise.all([
        api.getDashboardSummary(),
        api.getDistricts(),
        api.getIncidents({ page_size: 200 }),
        api.getResources({ page_size: 200 }),
      ]);
      setSummary(sumRes);
      setDistricts(distRes);
      setIncidents(incRes.items || []);
      setResources(resRes.items || []);
    } catch (e: any) {
      setError(e.message || "Failed to connect to GeoShield backend.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, []);

  if (loading && !summary) {
    return (
      <div className="flex h-72 items-center justify-center text-cyan-300">
        <RefreshCw className="mr-2 h-5 w-5 animate-spin" /> Loading live geospatial telemetry...
      </div>
    );
  }

  if (error) {
    return (
      <Card className="border-red-500/40 bg-red-950/20 text-red-200">
        <div className="font-semibold">Backend Connection Error</div>
        <p className="mt-1 text-sm text-red-200/80">{error}</p>
        <Button variant="secondary" size="sm" className="mt-3" onClick={loadData}>
          Retry Connection
        </Button>
      </Card>
    );
  }

  const kpis = summary?.kpis || {};
  const kpiCards = [
    {
      label: "Total Incidents",
      value: kpis.total_incidents ?? 0,
      sub: "Recorded in database",
      icon: Activity,
      accent: "text-cyan-300 border-cyan-500/30 bg-cyan-500/10",
    },
    {
      label: "Active / Monitoring",
      value: kpis.active_incidents ?? 0,
      sub: "Ongoing situational load",
      icon: Flame,
      accent: "text-rose-300 border-rose-500/30 bg-rose-500/10",
    },
    {
      label: "Critical Locations",
      value: kpis.critical_risk_locations ?? 0,
      sub: "Severity-4 incidents",
      icon: ShieldAlert,
      accent: "text-red-300 border-red-500/30 bg-red-500/10",
    },
    {
      label: "High / Critical Districts",
      value: kpis.high_risk_districts ?? 0,
      sub: `Out of ${districts.length} mapped`,
      icon: AlertTriangle,
      accent: "text-orange-300 border-orange-500/30 bg-orange-500/10",
    },
    {
      label: "Emergency Resources",
      value: kpis.emergency_resources ?? 0,
      sub: "Hospitals, shelters & hubs",
      icon: Building2,
      accent: "text-teal-300 border-teal-500/30 bg-teal-500/10",
    },
    {
      label: "DBSCAN Hotspots",
      value: kpis.hotspot_clusters ?? 0,
      sub: "Historical spatial clusters",
      icon: Radar,
      accent: "text-violet-300 border-violet-500/30 bg-violet-500/10",
    },
  ];

  return (
    <div className="space-y-5">
      <SectionHeader
        title="Geospatial Command Overview"
        subtitle="Real-time database-driven disaster intelligence across Andhra Pradesh & the Krishna–Godavari Basin"
        action={
          <>
            <Button variant="secondary" size="sm" onClick={loadData}>
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
              Refresh Telemetry
            </Button>
            <Button size="sm" onClick={() => onNavigate("map")}>
              <MapPin className="h-3.5 w-3.5" />
              Open Full GIS Map
            </Button>
          </>
        }
      />

      {summary?.demo_data_notice?.contains_demo_data && (
        <DemoDataBanner
          countText={`Database currently includes ${summary.demo_data_notice.demo_incident_count} synthetic demo incidents and ${summary.demo_data_notice.demo_resource_count} synthetic demo resources for Andhra Pradesh academic evaluation.`}
        />
      )}

      {/* KPI Grid */}
      <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        {kpiCards.map((c) => {
          const Icon = c.icon;
          return (
            <Card key={c.label} className="p-4 transition hover:border-cyan-400/40">
              <div className="flex items-start justify-between">
                <div className="text-xs font-medium text-slate-400">{c.label}</div>
                <div className={`rounded-lg border p-1.5 ${c.accent}`}>
                  <Icon className="h-4 w-4" />
                </div>
              </div>
              <div className="mt-2 font-mono text-2xl font-bold text-slate-50">{c.value}</div>
              <div className="mt-1 text-[11px] text-slate-400">{c.sub}</div>
            </Card>
          );
        })}
      </div>

      {/* Interactive Command Map + Hotspot Summary */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-3">
        <div className="xl:col-span-2">
          <div className="mb-2 flex items-center justify-between">
            <h2 className="font-display text-base font-semibold text-cyan-200">
              Krishna–Godavari Live Situational Map
            </h2>
            <button
              type="button"
              onClick={() => onNavigate("map")}
              className="text-xs text-cyan-400 hover:underline"
            >
              Launch Full Layer Controls →
            </button>
          </div>
          <GeoShieldMap
            districts={districts}
            incidents={incidents}
            resources={resources}
            clusters={summary?.hotspot_summary?.top_clusters || []}
            heightClass="h-[380px]"
            compact
            defaultResources={false}
          />
        </div>

        <Card className="flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between">
              <h2 className="font-display text-base font-semibold text-slate-100">
                Active Hotspot Clusters
              </h2>
              <Badge variant="violet">DBSCAN</Badge>
            </div>
            <p className="mt-1 text-[11px] text-slate-400">
              Spherical Haversine clustering of recorded events (not a disaster forecast).
            </p>
            <div className="mt-3 space-y-2.5">
              {(summary?.hotspot_summary?.top_clusters || []).map((cl: any) => (
                <div
                  key={cl.cluster_id}
                  className="rounded-lg border border-violet-500/25 bg-[#071127]/90 p-3"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-xs font-semibold text-violet-300">
                      {cl.cluster_id} • {cl.primary_district}
                    </span>
                    <Badge variant="cyan">{cl.incident_count} incidents</Badge>
                  </div>
                  <div className="mt-1 flex items-center justify-between text-xs text-slate-300">
                    <span>Dominant: {cl.dominant_category}</span>
                    <span className="font-mono text-[11px] text-slate-400">
                      R ≈ {cl.radius_km} km
                    </span>
                  </div>
                </div>
              ))}
              {!(summary?.hotspot_summary?.top_clusters || []).length && (
                <div className="rounded-lg border border-slate-800 p-4 text-center text-xs text-slate-400">
                  No dense clusters identified under default DBSCAN threshold.
                </div>
              )}
            </div>
          </div>
          <Button
            variant="violet"
            size="sm"
            className="mt-4 w-full"
            onClick={() => onNavigate("hotspots")}
          >
            Inspect Full Hotspot Analysis
          </Button>
        </Card>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <h2 className="font-display text-base font-semibold text-slate-100">
            Incident Category Distribution
          </h2>
          <p className="mb-3 text-xs text-slate-400">
            Count of database incident records across NDMA-aligned hazard categories
          </p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={summary?.category_distribution || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="category" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} allowDecimals={false} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#071127",
                    border: "1px solid rgba(34,211,238,0.3)",
                    borderRadius: 8,
                    fontSize: 12,
                  }}
                />
                <Bar dataKey="count" fill="#22d3ee" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card>
          <h2 className="font-display text-base font-semibold text-slate-100">
            District Risk Distribution
          </h2>
          <p className="mb-3 text-xs text-slate-400">
            Explainable historical & exposure classification tiers
          </p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={(summary?.risk_distribution || []).filter((x: any) => x.count > 0)}
                  dataKey="count"
                  nameKey="level"
                  cx="50%"
                  cy="50%"
                  innerRadius={52}
                  outerRadius={82}
                  paddingAngle={4}
                >
                  {(summary?.risk_distribution || [])
                    .filter((x: any) => x.count > 0)
                    .map((entry: any) => (
                      <Cell key={entry.level} fill={RISK_COLORS[entry.level] || "#22d3ee"} />
                    ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#071127",
                    border: "1px solid rgba(34,211,238,0.3)",
                    borderRadius: 8,
                    fontSize: 12,
                  }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-1 flex flex-wrap justify-center gap-3 text-xs">
            {(summary?.risk_distribution || []).map((r: any) => (
              <div key={r.level} className="flex items-center gap-1.5">
                <span
                  className="h-2.5 w-2.5 rounded-full"
                  style={{ background: RISK_COLORS[r.level] }}
                />
                <span className="text-slate-300">
                  {r.level}: <strong className="font-mono">{r.count}</strong>
                </span>
              </div>
            ))}
          </div>
        </Card>
      </div>

      {/* District Stats & Recent Activity */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
        <Card>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="font-display text-base font-semibold text-slate-100">
              District-Wise Intelligence Summary
            </h2>
            <button
              type="button"
              onClick={() => onNavigate("risk")}
              className="text-xs text-cyan-400 hover:underline"
            >
              Explainable Risk Factors →
            </button>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400">
                  <th className="py-2 pr-3">District</th>
                  <th className="py-2 px-2 text-center">Incidents</th>
                  <th className="py-2 px-2 text-center">Active</th>
                  <th className="py-2 px-2 text-center">Resources</th>
                  <th className="py-2 pl-2 text-right">Risk Score</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {(summary?.district_statistics || []).map((d: any) => (
                  <tr key={d.id} className="hover:bg-cyan-500/5">
                    <td className="py-2.5 pr-3 font-medium text-slate-100">
                      {d.name}{" "}
                      <span className="font-mono text-[10px] text-slate-500">{d.code}</span>
                    </td>
                    <td className="py-2.5 px-2 text-center font-mono">{d.incident_count}</td>
                    <td className="py-2.5 px-2 text-center font-mono text-rose-300">
                      {d.active_incidents}
                    </td>
                    <td className="py-2.5 px-2 text-center font-mono text-teal-300">
                      {d.resource_count}
                    </td>
                    <td className="py-2.5 pl-2 text-right">
                      <span
                        className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 font-mono text-[11px] ${riskBadgeClass(
                          d.risk_level
                        )}`}
                      >
                        {Number(d.risk_score).toFixed(1)} • {d.risk_level}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>

        <Card>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="font-display text-base font-semibold text-slate-100">
              Recent Incident Activity
            </h2>
            <button
              type="button"
              onClick={() => onNavigate("incidents")}
              className="text-xs text-cyan-400 hover:underline"
            >
              Manage All Incidents →
            </button>
          </div>
          <div className="space-y-2.5">
            {(summary?.recent_activity || []).map((inc: Incident) => (
              <div
                key={inc.id}
                className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-800/90 bg-[#071126]/80 px-3 py-2.5"
              >
                <div className="min-w-0">
                  <div className="truncate text-xs font-semibold text-slate-100">{inc.name}</div>
                  <div className="mt-0.5 text-[11px] text-slate-400">
                    {inc.district_name} • {inc.category} • {formatDateTime(inc.occurred_at)}
                  </div>
                </div>
                <div className="flex items-center gap-1.5">
                  <span
                    className={`rounded-full border px-2 py-0.5 text-[10px] font-medium ${riskBadgeClass(
                      inc.severity
                    )}`}
                  >
                    {inc.severity}
                  </span>
                  <span
                    className={`rounded-full border px-2 py-0.5 text-[10px] font-medium ${statusBadgeClass(
                      inc.status
                    )}`}
                  >
                    {inc.status}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div>
  );
};
