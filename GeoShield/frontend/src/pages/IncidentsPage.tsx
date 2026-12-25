import React, { useCallback, useEffect, useState } from "react";
import { Edit2, Eye, MapPin, Plus, Search, Trash2, X } from "lucide-react";
import { api } from "@/lib/api";
import type { District, Incident, IncidentCategory, IncidentStatus, SeverityLevel } from "@/types/geoshield";
import { Badge, Button, Card, DemoDataBanner, SectionHeader } from "@/components/ui/primitives";
import { GeoShieldMap } from "@/components/map/GeoShieldMap";
import { formatDateTime, riskBadgeClass, statusBadgeClass } from "@/lib/utils";

const CATEGORIES: IncidentCategory[] = [
  "Flood",
  "Cyclone",
  "Landslide",
  "Drought",
  "Earthquake",
  "Fire",
  "Other",
];
const SEVERITIES: SeverityLevel[] = ["Low", "Moderate", "High", "Critical"];
const STATUSES: IncidentStatus[] = ["Active", "Monitoring", "Contained", "Resolved"];

interface FormState {
  name: string;
  category: IncidentCategory;
  latitude: string;
  longitude: string;
  district_name: string;
  severity: SeverityLevel;
  status: IncidentStatus;
  affected_population: string;
  data_source: string;
  description: string;
}

const emptyForm = (lat = 16.5193, lon = 80.6305): FormState => ({
  name: "",
  category: "Flood",
  latitude: String(lat),
  longitude: String(lon),
  district_name: "",
  severity: "High",
  status: "Active",
  affected_population: "0",
  data_source: "Manual GIS Registration",
  description: "",
});

export const IncidentsPage: React.FC<{
  prefillCoord?: { lat: number; lon: number } | null;
  onClearPrefill?: () => void;
}> = ({ prefillCoord, onClearPrefill }) => {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [districts, setDistricts] = useState<District[]>([]);
  const [total, setTotal] = useState(0);
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("All");
  const [severityFilter, setSeverityFilter] = useState("All");
  const [statusFilter, setStatusFilter] = useState("All");
  const [districtFilter, setDistrictFilter] = useState("All");

  const [modalOpen, setModalOpen] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [form, setForm] = useState<FormState>(emptyForm());
  const [detailIncident, setDetailIncident] = useState<Incident | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Incident | null>(null);
  const [feedback, setFeedback] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const loadData = useCallback(async () => {
    const [incRes, distRes] = await Promise.all([
      api.getIncidents({
        search,
        category: categoryFilter,
        severity: severityFilter,
        status: statusFilter,
        district: districtFilter,
        page_size: 200,
      }),
      api.getDistricts(),
    ]);
    setIncidents(incRes.items || []);
    setTotal(incRes.total || 0);
    setDistricts(distRes);
  }, [search, categoryFilter, severityFilter, statusFilter, districtFilter]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  useEffect(() => {
    if (prefillCoord) {
      setEditingId(null);
      setForm(emptyForm(prefillCoord.lat, prefillCoord.lon));
      setModalOpen(true);
      onClearPrefill?.();
    }
  }, [prefillCoord, onClearPrefill]);

  const openCreate = () => {
    setEditingId(null);
    setForm(emptyForm());
    setModalOpen(true);
  };

  const openEdit = (inc: Incident) => {
    setEditingId(inc.id);
    setForm({
      name: inc.name,
      category: inc.category,
      latitude: String(inc.latitude),
      longitude: String(inc.longitude),
      district_name: inc.district_name,
      severity: inc.severity,
      status: inc.status,
      affected_population: String(inc.affected_population),
      data_source: inc.data_source,
      description: inc.description,
    });
    setModalOpen(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setFeedback(null);
    try {
      const payload = {
        name: form.name.trim(),
        category: form.category,
        latitude: parseFloat(form.latitude),
        longitude: parseFloat(form.longitude),
        district_name: form.district_name || undefined,
        severity: form.severity,
        status: form.status,
        affected_population: parseInt(form.affected_population || "0", 10) || 0,
        data_source: form.data_source.trim() || "Manual GIS Registration",
        description: form.description.trim(),
      };
      if (editingId) {
        await api.updateIncident(editingId, payload);
        setFeedback("Incident updated and district risk scores recalculated.");
      } else {
        await api.createIncident(payload);
        setFeedback("New incident registered in database and spatially assigned to district.");
      }
      setModalOpen(false);
      await loadData();
    } catch (err: any) {
      setFeedback(`Error: ${err.message}`);
    } finally {
      setSaving(false);
    }
  };

  const confirmDelete = async () => {
    if (!deleteTarget) return;
    await api.deleteIncident(deleteTarget.id);
    setDeleteTarget(null);
    setFeedback(`Deleted incident ${deleteTarget.incident_code}.`);
    await loadData();
  };

  return (
    <div className="space-y-4">
      <SectionHeader
        title="Incident Management"
        subtitle="Full create, read, update, and delete workflows with map-based WGS84 coordinate selection and automatic Shapely district matching"
        action={
          <Button onClick={openCreate}>
            <Plus className="h-4 w-4" />
            Register Incident
          </Button>
        }
      />

      <DemoDataBanner />

      {feedback && (
        <div className="flex items-center justify-between rounded-lg border border-cyan-500/35 bg-cyan-500/10 px-4 py-2 text-xs text-cyan-200">
          <span>{feedback}</span>
          <button type="button" onClick={() => setFeedback(null)}>
            <X className="h-3.5 w-3.5" />
          </button>
        </div>
      )}

      {/* Search & Filter Toolbar */}
      <Card className="p-3.5">
        <div className="grid grid-cols-1 gap-2.5 md:grid-cols-6">
          <div className="relative md:col-span-2">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search name, code, district, source..."
              className="holo-input pl-9"
            />
          </div>
          <select value={districtFilter} onChange={(e) => setDistrictFilter(e.target.value)} className="holo-select">
            <option value="All">All Districts</option>
            {districts.map((d) => (
              <option key={d.id} value={d.name}>{d.name}</option>
            ))}
          </select>
          <select value={categoryFilter} onChange={(e) => setCategoryFilter(e.target.value)} className="holo-select">
            <option value="All">All Categories</option>
            {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
          <select value={severityFilter} onChange={(e) => setSeverityFilter(e.target.value)} className="holo-select">
            <option value="All">All Severities</option>
            {SEVERITIES.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
          <select value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)} className="holo-select">
            <option value="All">All Statuses</option>
            {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>
        </div>
      </Card>

      {/* Incidents Table */}
      <Card className="p-0 overflow-hidden">
        <div className="flex items-center justify-between border-b border-slate-800 px-4 py-3 text-xs text-slate-400">
          <span>
            Showing <strong className="font-mono text-cyan-300">{incidents.length}</strong> of{" "}
            <strong className="font-mono text-slate-200">{total}</strong> incidents
          </span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#071127] text-[11px] uppercase tracking-wider text-slate-400">
              <tr>
                <th className="px-4 py-3">Code & Incident</th>
                <th className="px-3 py-3">Category</th>
                <th className="px-3 py-3">District & Coords</th>
                <th className="px-3 py-3">Severity</th>
                <th className="px-3 py-3">Status</th>
                <th className="px-3 py-3">Recorded</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {incidents.map((inc) => (
                <tr key={inc.id} className="hover:bg-cyan-500/5">
                  <td className="px-4 py-3">
                    <div className="font-semibold text-slate-100">{inc.name}</div>
                    <div className="mt-0.5 flex items-center gap-1.5 font-mono text-[10px] text-slate-400">
                      <span>{inc.incident_code}</span>
                      {inc.is_demo_data && <Badge variant="demo" className="py-0 text-[9px]">DEMO</Badge>}
                    </div>
                  </td>
                  <td className="px-3 py-3">
                    <Badge variant="cyan">{inc.category}</Badge>
                  </td>
                  <td className="px-3 py-3">
                    <div className="text-slate-200">{inc.district_name}</div>
                    <div className="font-mono text-[10px] text-slate-400">
                      {inc.latitude.toFixed(4)}, {inc.longitude.toFixed(4)}
                    </div>
                  </td>
                  <td className="px-3 py-3">
                    <span className={`rounded-full border px-2 py-0.5 text-[11px] font-medium ${riskBadgeClass(inc.severity)}`}>
                      {inc.severity}
                    </span>
                  </td>
                  <td className="px-3 py-3">
                    <span className={`rounded-full border px-2 py-0.5 text-[11px] font-medium ${statusBadgeClass(inc.status)}`}>
                      {inc.status}
                    </span>
                  </td>
                  <td className="px-3 py-3 text-slate-400">{formatDateTime(inc.occurred_at)}</td>
                  <td className="px-4 py-3 text-right">
                    <div className="inline-flex items-center gap-1">
                      <button
                        type="button"
                        onClick={() => setDetailIncident(inc)}
                        className="rounded p-1.5 text-slate-400 hover:bg-slate-800 hover:text-cyan-300"
                        title="View Details"
                      >
                        <Eye className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => openEdit(inc)}
                        className="rounded p-1.5 text-slate-400 hover:bg-slate-800 hover:text-teal-300"
                        title="Edit Incident"
                      >
                        <Edit2 className="h-3.5 w-3.5" />
                      </button>
                      <button
                        type="button"
                        onClick={() => setDeleteTarget(inc)}
                        className="rounded p-1.5 text-slate-400 hover:bg-red-950/70 hover:text-red-300"
                        title="Delete Incident"
                      >
                        <Trash2 className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
              {!incidents.length && (
                <tr>
                  <td colSpan={7} className="px-4 py-10 text-center text-slate-400">
                    No incidents match the selected filters.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Register / Edit Modal with Interactive Map Location Picker */}
      {modalOpen && (
        <div className="fixed inset-0 z-[1500] flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm">
          <div className="max-h-[92vh] w-full max-w-4xl overflow-y-auto rounded-2xl border border-cyan-400/30 bg-[#081229] p-6 shadow-2xl">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="font-display text-lg font-bold text-slate-50">
                {editingId ? "Edit Disaster Incident" : "Register New Disaster Incident"}
              </h2>
              <button type="button" onClick={() => setModalOpen(false)} className="text-slate-400 hover:text-white">
                <X className="h-5 w-5" />
              </button>
            </div>
            <form onSubmit={handleSubmit} className="grid grid-cols-1 gap-4 lg:grid-cols-2">
              <div className="space-y-3">
                <div>
                  <label className="mb-1 block text-xs text-slate-300">Incident Name *</label>
                  <input
                    required
                    minLength={3}
                    value={form.name}
                    onChange={(e) => setForm({ ...form, name: e.target.value })}
                    placeholder="e.g., Vijayawada Basin Waterlogging Alert"
                    className="holo-input"
                  />
                </div>
                <div className="grid grid-cols-2 gap-2.5">
                  <div>
                    <label className="mb-1 block text-xs text-slate-300">Category *</label>
                    <select
                      value={form.category}
                      onChange={(e) => setForm({ ...form, category: e.target.value as IncidentCategory })}
                      className="holo-select w-full"
                    >
                      {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
                    </select>
                  </div>
                  <div>
                    <label className="mb-1 block text-xs text-slate-300">Severity *</label>
                    <select
                      value={form.severity}
                      onChange={(e) => setForm({ ...form, severity: e.target.value as SeverityLevel })}
                      className="holo-select w-full"
                    >
                      {SEVERITIES.map((s) => <option key={s} value={s}>{s}</option>)}
                    </select>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-2.5">
                  <div>
                    <label className="mb-1 block text-xs text-slate-300">Latitude (WGS84) *</label>
                    <input
                      required
                      type="number"
                      step="any"
                      min={-90}
                      max={90}
                      value={form.latitude}
                      onChange={(e) => setForm({ ...form, latitude: e.target.value })}
                      className="holo-input font-mono"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs text-slate-300">Longitude (WGS84) *</label>
                    <input
                      required
                      type="number"
                      step="any"
                      min={-180}
                      max={180}
                      value={form.longitude}
                      onChange={(e) => setForm({ ...form, longitude: e.target.value })}
                      className="holo-input font-mono"
                    />
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-2.5">
                  <div>
                    <label className="mb-1 block text-xs text-slate-300">District (Auto-matched if blank)</label>
                    <select
                      value={form.district_name}
                      onChange={(e) => setForm({ ...form, district_name: e.target.value })}
                      className="holo-select w-full"
                    >
                      <option value="">Auto-detect via GIS Polygon</option>
                      {districts.map((d) => <option key={d.id} value={d.name}>{d.name}</option>)}
                    </select>
                  </div>
                  <div>
                    <label className="mb-1 block text-xs text-slate-300">Status</label>
                    <select
                      value={form.status}
                      onChange={(e) => setForm({ ...form, status: e.target.value as IncidentStatus })}
                      className="holo-select w-full"
                    >
                      {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
                    </select>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-2.5">
                  <div>
                    <label className="mb-1 block text-xs text-slate-300">Affected Population</label>
                    <input
                      type="number"
                      min={0}
                      value={form.affected_population}
                      onChange={(e) => setForm({ ...form, affected_population: e.target.value })}
                      className="holo-input font-mono"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs text-slate-300">Data Source</label>
                    <input
                      value={form.data_source}
                      onChange={(e) => setForm({ ...form, data_source: e.target.value })}
                      className="holo-input"
                    />
                  </div>
                </div>
                <div>
                  <label className="mb-1 block text-xs text-slate-300">Description</label>
                  <textarea
                    rows={3}
                    value={form.description}
                    onChange={(e) => setForm({ ...form, description: e.target.value })}
                    placeholder="Operational notes, river gauge context, or impact summary..."
                    className="holo-input"
                  />
                </div>
              </div>

              <div className="flex flex-col justify-between space-y-3">
                <div>
                  <div className="mb-1.5 flex items-center gap-1.5 text-xs font-medium text-cyan-300">
                    <MapPin className="h-3.5 w-3.5" />
                    Click on map to pick exact coordinates
                  </div>
                  <GeoShieldMap
                    districts={districts}
                    incidents={[]}
                    resources={[]}
                    compact
                    heightClass="h-[340px]"
                    selectableLocation={
                      !isNaN(parseFloat(form.latitude)) && !isNaN(parseFloat(form.longitude))
                        ? { lat: parseFloat(form.latitude), lon: parseFloat(form.longitude) }
                        : null
                    }
                    onSelectLocation={(lat, lon) =>
                      setForm((prev) => ({
                        ...prev,
                        latitude: String(lat),
                        longitude: String(lon),
                      }))
                    }
                  />
                </div>
                <div className="flex justify-end gap-2 pt-2">
                  <Button type="button" variant="ghost" onClick={() => setModalOpen(false)}>
                    Cancel
                  </Button>
                  <Button type="submit" disabled={saving}>
                    {saving ? "Saving..." : editingId ? "Save Changes" : "Register Incident"}
                  </Button>
                </div>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Detail Modal */}
      {detailIncident && (
        <div className="fixed inset-0 z-[1500] flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm">
          <Card className="w-full max-w-lg space-y-3 border-cyan-400/35 bg-[#081229]">
            <div className="flex items-start justify-between">
              <div>
                <div className="font-mono text-xs text-cyan-400">{detailIncident.incident_code}</div>
                <h3 className="font-display text-lg font-bold text-slate-50">{detailIncident.name}</h3>
              </div>
              <button type="button" onClick={() => setDetailIncident(null)} className="text-slate-400 hover:text-white">
                <X className="h-5 w-5" />
              </button>
            </div>
            <div className="flex flex-wrap gap-2">
              <Badge variant="cyan">{detailIncident.category}</Badge>
              <span className={`rounded-full border px-2.5 py-0.5 text-xs ${riskBadgeClass(detailIncident.severity)}`}>
                {detailIncident.severity}
              </span>
              <span className={`rounded-full border px-2.5 py-0.5 text-xs ${statusBadgeClass(detailIncident.status)}`}>
                {detailIncident.status}
              </span>
              {detailIncident.is_demo_data && <Badge variant="demo">DEMO DATA</Badge>}
            </div>
            <p className="text-sm text-slate-300">{detailIncident.description || "No description provided."}</p>
            <div className="grid grid-cols-2 gap-2 rounded-lg border border-slate-800 bg-[#060d1f] p-3 text-xs">
              <div><span className="text-slate-400">District:</span> {detailIncident.district_name}</div>
              <div><span className="text-slate-400">Affected:</span> {detailIncident.affected_population.toLocaleString()}</div>
              <div className="font-mono"><span className="text-slate-400">Lat:</span> {detailIncident.latitude}</div>
              <div className="font-mono"><span className="text-slate-400">Lon:</span> {detailIncident.longitude}</div>
              <div className="col-span-2"><span className="text-slate-400">Source:</span> {detailIncident.data_source}</div>
              <div className="col-span-2 font-mono text-[11px] text-slate-400">WKT: {detailIncident.geom_wkt}</div>
            </div>
          </Card>
        </div>
      )}

      {/* Delete Confirmation Modal */}
      {deleteTarget && (
        <div className="fixed inset-0 z-[1500] flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm">
          <Card className="w-full max-w-md space-y-4 border-red-500/40 bg-[#0b1224]">
            <h3 className="font-display text-base font-bold text-red-300">Confirm Incident Deletion</h3>
            <p className="text-xs text-slate-300">
              Permanently remove <strong>{deleteTarget.name}</strong> ({deleteTarget.incident_code}) from the database? District risk scores will be automatically recalculated.
            </p>
            <div className="flex justify-end gap-2">
              <Button variant="ghost" size="sm" onClick={() => setDeleteTarget(null)}>Cancel</Button>
              <Button variant="danger" size="sm" onClick={confirmDelete}>Delete Permanently</Button>
            </div>
          </Card>
        </div>
      )}
    </div>
  );
};
