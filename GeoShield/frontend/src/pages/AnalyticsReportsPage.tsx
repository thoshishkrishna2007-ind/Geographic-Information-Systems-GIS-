import React, { useEffect, useState } from "react";
import { Download, FileSpreadsheet, FileText, Table as TableIcon } from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "@/lib/api";
import type { District } from "@/types/geoshield";
import { Badge, Button, Card, SectionHeader } from "@/components/ui/primitives";

export const AnalyticsReportsPage: React.FC = () => {
  const [analytics, setAnalytics] = useState<any>(null);
  const [districts, setDistricts] = useState<District[]>([]);
  const [districtFilter, setDistrictFilter] = useState("All");
  const [categoryFilter, setCategoryFilter] = useState("All");
  const [severityFilter, setSeverityFilter] = useState("All");

  useEffect(() => {
    api.getDistricts().then(setDistricts);
  }, []);

  useEffect(() => {
    api
      .getAnalytics({
        district: districtFilter,
        category: categoryFilter,
        severity: severityFilter,
      })
      .then(setAnalytics);
  }, [districtFilter, categoryFilter, severityFilter]);

  const exportParams = {
    district: districtFilter,
    category: categoryFilter,
    severity: severityFilter,
  };

  return (
    <div className="space-y-5">
      <SectionHeader
        title="Analytics & Publication Reports"
        subtitle="Filtered geospatial analytics with real-time ReportLab PDF (embedded charts), multi-sheet Excel, and CSV report generation"
        action={
          <>
            <a href={api.getExportUrl("csv", exportParams)} download>
              <Button variant="secondary" size="sm">
                <TableIcon className="h-3.5 w-3.5" /> Export CSV
              </Button>
            </a>
            <a href={api.getExportUrl("excel", exportParams)} download>
              <Button variant="violet" size="sm">
                <FileSpreadsheet className="h-3.5 w-3.5" /> Export Excel
              </Button>
            </a>
            <a href={api.getExportUrl("pdf", exportParams)} download>
              <Button size="sm">
                <FileText className="h-3.5 w-3.5" /> Download PDF Report
              </Button>
            </a>
          </>
        }
      />

      {/* Analytical Filters */}
      <Card className="p-3.5">
        <div className="flex flex-wrap items-center gap-3">
          <select value={districtFilter} onChange={(e) => setDistrictFilter(e.target.value)} className="holo-select text-xs">
            <option value="All">All Districts</option>
            {districts.map((d) => <option key={d.id} value={d.name}>{d.name}</option>)}
          </select>
          <select value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)} className="holo-select text-xs">
            {["All", "Flood", "Cyclone", "Landslide", "Drought", "Earthquake", "Fire", "Other"].map((c) => (
              <option key={c} value={c}>{c === "All" ? "All Categories" : c}</option>
            ))}
          </select>
          <select value={severityFilter} onChange={(e) => setSeverityFilter(e.target.value)} className="holo-select text-xs">
            {["All", "Critical", "High", "Moderate", "Low"].map((s) => (
              <option key={s} value={s}>{s === "All" ? "All Severities" : s}</option>
            ))}
          </select>
          <div className="ml-auto flex items-center gap-2 text-xs">
            <Badge variant="cyan">
              Matching Incidents: {analytics?.total_matching_incidents ?? 0}
            </Badge>
            <Badge variant="violet">
              Hotspot Clusters: {analytics?.hotspot_summary?.cluster_count ?? 0}
            </Badge>
          </div>
        </div>
      </Card>

      {/* Row 1: Incident Trends + District Comparison */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
        <Card>
          <h2 className="font-display text-base font-semibold text-slate-100">
            Incident Trends Over Time
          </h2>
          <p className="mb-3 text-xs text-slate-400">Monthly incident volume and high/critical event trajectory</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={analytics?.trends || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="period" stroke="#94a3b8" fontSize={11} />
                <YAxis stroke="#94a3b8" fontSize={11} allowDecimals={false} />
                <Tooltip contentStyle={{ backgroundColor: "#071127", border: "1px solid rgba(34,211,238,0.3)", borderRadius: 8, fontSize: 12 }} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Area type="monotone" dataKey="total" name="Total Incidents" stroke="#22d3ee" fill="#22d3ee" fillOpacity={0.2} />
                <Area type="monotone" dataKey="critical" name="Critical" stroke="#ef4444" fill="#ef4444" fillOpacity={0.25} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card>
          <h2 className="font-display text-base font-semibold text-slate-100">
            District Risk Score vs Incident Count
          </h2>
          <p className="mb-3 text-xs text-slate-400">Cross-district comparison across the Krishna–Godavari basin</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics?.district_comparisons || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="district" stroke="#94a3b8" fontSize={10} />
                <YAxis stroke="#94a3b8" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: "#071127", border: "1px solid rgba(34,211,238,0.3)", borderRadius: 8, fontSize: 12 }} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="risk_score" name="Risk Score (0-100)" fill="#f97316" radius={[4, 4, 0, 0]} />
                <Bar dataKey="incidents" name="Incidents" fill="#22d3ee" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>
      </div>

      {/* Row 2: Resource Availability + Report Contents Preview */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
        <Card>
          <h2 className="font-display text-base font-semibold text-slate-100">
            Emergency Resource Capacity Availability
          </h2>
          <p className="mb-3 text-xs text-slate-400">Total vs available capacity across mapped emergency facility types</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={analytics?.resource_availability || []}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                <XAxis dataKey="category" stroke="#94a3b8" fontSize={10} />
                <YAxis stroke="#94a3b8" fontSize={11} />
                <Tooltip contentStyle={{ backgroundColor: "#071127", border: "1px solid rgba(20,184,166,0.35)", borderRadius: 8, fontSize: 12 }} />
                <Legend wrapperStyle={{ fontSize: 11 }} />
                <Bar dataKey="capacity" name="Total Capacity" fill="#334155" radius={[4, 4, 0, 0]} />
                <Bar dataKey="available" name="Available Capacity" fill="#14b8a6" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Card>

        <Card className="flex flex-col justify-between">
          <div>
            <h2 className="font-display text-base font-semibold text-slate-100">
              Exportable Academic & Operational Report Contents
            </h2>
            <p className="mt-1 text-xs text-slate-400">
              All exports dynamically honor your active District, Category, and Severity filters above.
            </p>
            <ul className="mt-3 space-y-2 text-xs text-slate-300">
              <li className="rounded-lg border border-slate-800 bg-[#060e20] p-2.5">
                <strong className="text-cyan-300">ReportLab PDF Report:</strong> Project header, UTC generation date, selected filters, KPI table, embedded high-DPI Matplotlib charts, district risk table, DBSCAN hotspot table, open data sources, methodology, and limitations.
              </li>
              <li className="rounded-lg border border-slate-800 bg-[#060e20] p-2.5">
                <strong className="text-violet-300">Excel Workbook (.xlsx):</strong> Four styled worksheets — Executive Summary, Incidents, District Risk Intelligence, and Emergency Resources.
              </li>
              <li className="rounded-lg border border-slate-800 bg-[#060e20] p-2.5">
                <strong className="text-teal-300">CSV Export (.csv):</strong> UTF-8 BOM tabular export of filtered incidents with WGS84 coordinates, DEMO flags, and source provenance.
              </li>
            </ul>
          </div>
          <div className="mt-4 flex flex-wrap gap-2">
            <a href={api.getExportUrl("pdf", exportParams)} download>
              <Button size="sm">
                <Download className="h-3.5 w-3.5" /> Generate PDF Now
              </Button>
            </a>
          </div>
        </Card>
      </div>
    </div>
  );
};
