import React, { useCallback, useEffect, useState } from "react";
import { Building2, Edit2, MapPin, Plus, Search, Trash2, X } from "lucide-react";
import { api } from "@/lib/api";
import type { District, EmergencyResource, ResourceCategory, ResourceStatus } from "@/types/geoshield";
import { Badge, Button, Card, DemoDataBanner, SectionHeader } from "@/components/ui/primitives";
import { GeoShieldMap } from "@/components/map/GeoShieldMap";
import { statusBadgeClass } from "@/lib/utils";

const RES_CATEGORIES: ResourceCategory[] = [
  "Hospital",
  "Medical Centre",
  "Shelter",
  "Relief Centre",
  "Fire Station",
  "Emergency Response Facility",
];
const RES_STATUSES: ResourceStatus[] = ["Operational", "Limited", "Standby", "Offline"];

const defaultForm = {
  name: "",
  category: "Shelter" as ResourceCategory,
  latitude: "16.5193",
  longitude: "80.6305",
  district_name: "",
  capacity: "500",
  available_capacity: "350",
  status: "Operational" as ResourceStatus,
  contact_info: "DEMO-ONLY (Synthetic Academic Entry)",
  address: "",
  notes: "",
};

export const ResourcesPage: React.FC = () => {
  const [resources, setResources] = useState<EmergencyResource[]>([]);
  const [districts, setDistricts] = useState<District[]>([]);
  const [search, setSearch] = useState("");
  const [catFilter, setCatFilter] = useState("All");
  const [distFilter, setDistFilter] = useState("All");
  const [showMap, setShowMap] = useState(true);

  const [modalOpen, setModalOpen] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [form, setForm] = useState(defaultForm);
  const [deleteTarget, setDeleteTarget] = useState<EmergencyResource | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(async () => {
    const [resData, distData] = await Promise.all([
      api.getResources({ search, category: catFilter, district: distFilter, page_size: 200 }),
      api.getDistricts(),
    ]);
    setResources(resData.items || []);
    setDistricts(distData);
  }, [search, catFilter, distFilter]);

  useEffect(() => {
    load();
  }, [load]);

  const openAdd = () => {
    setEditingId(null);
    setForm(defaultForm);
    setModalOpen(true);
  };

  const openEdit = (r: EmergencyResource) => {
    setEditingId(r.id);
    setForm({
      name: r.name,
      category: r.category,
      latitude: String(r.latitude),
      longitude: String(r.longitude),
      district_name: r.district_name,
      capacity: String(r.capacity),
      available_capacity: String(r.available_capacity),
      status: r.status,
      contact_info: r.contact_info,
      address: r.address,
      notes: r.notes,
    });
    setModalOpen(true);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const payload = {
      name: form.name.trim(),
      category: form.category,
      latitude: parseFloat(form.latitude),
      longitude: parseFloat(form.longitude),
      district_name: form.district_name || undefined,
      capacity: parseInt(form.capacity || "0", 10) || 0,
      available_capacity: parseInt(form.available_capacity || "0", 10) || 0,
      status: form.status,
      contact_info: form.contact_info.trim() || "Not provided",
      address: form.address.trim(),
      notes: form.notes.trim(),
    };
    if (editingId) {
      await api.updateResource(editingId, payload);
      setNotice("Emergency resource updated.");
    } else {
      await api.createResource(payload);
      setNotice("New emergency resource added to database.");
    }
    setModalOpen(false);
    await load();
  };

  const confirmDelete = async () => {
    if (!deleteTarget) return;
    await api.deleteResource(deleteTarget.id);
    setNotice(`Removed ${deleteTarget.name}.`);
    setDeleteTarget(null);
    await load();
  };

  const totalCap = resources.reduce((acc, r) => acc + r.capacity, 0);
  const availCap = resources.reduce((acc, r) => acc + r.available_capacity, 0);

  return (
    <div className="space-y-4">
      <SectionHeader
        title="Emergency Resource Mapping"
        subtitle="Manage hospitals, medical centres, shelters, relief hubs, fire stations, and emergency response facilities across districts"
        action={
          <>
            <Button variant="secondary" size="sm" onClick={() => setShowMap((s) => !s)}>
              <MapPin className="h-3.5 w-3.5" />
              {showMap ? "Hide Resource Map" : "Show Resource Map"}
            </Button>
            <Button size="sm" onClick={openAdd}>
              <Plus className="h-3.5 w-3.5" />
              Add Facility
            </Button>
          </>
        }
      />

      <DemoDataBanner countText="Sample facilities are synthetic demonstration records with DEMO-ONLY placeholders (no fabricated real operational contacts)." />

      {notice && (
        <div className="rounded-lg border border-teal-500/35 bg-teal-500/10 px-4 py-2 text-xs text-teal-200">
          {notice}
        </div>
      )}

      {/* Filter & Summary Bar */}
      <Card className="p-3.5">
        <div className="grid grid-cols-1 gap-3 md:grid-cols-5">
          <div className="relative md:col-span-2">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search facility name, code, address..."
              className="holo-input pl-9"
            />
          </div>
          <select value={catFilter} onChange={(e) => setCatFilter(e.target.value)} className="holo-select">
            <option value="All">All Resource Categories</option>
            {RES_CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
          <select value={distFilter} onChange={(e) => setDistFilter(e.target.value)} className="holo-select">
            <option value="All">All Districts</option>
            {districts.map((d) => <option key={d.id} value={d.name}>{d.name}</option>)}
          </select>
          <div className="flex items-center justify-between rounded-lg border border-teal-500/25 bg-[#060e20] px-3 py-1.5 text-xs">
            <span className="text-slate-400">Available Cap:</span>
            <span className="font-mono font-bold text-teal-300">
              {availCap.toLocaleString()} / {totalCap.toLocaleString()}
            </span>
          </div>
        </div>
      </Card>

      {showMap && (
        <GeoShieldMap
          districts={districts}
          incidents={[]}
          resources={resources}
          heightClass="h-[360px]"
          compact
          defaultResources
          defaultClusters={false}
        />
      )}

      {/* Facility Cards Grid */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
        {resources.map((r) => {
          const pct = r.capacity > 0 ? Math.round((r.available_capacity / r.capacity) * 100) : 0;
          return (
            <Card key={r.id} className="flex flex-col justify-between space-y-3 p-4">
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <div className="rounded-lg border border-teal-500/30 bg-teal-500/10 p-1.5 text-teal-300">
                      <Building2 className="h-4 w-4" />
                    </div>
                    <div>
                      <h3 className="text-sm font-semibold text-slate-100">{r.name}</h3>
                      <div className="font-mono text-[10px] text-slate-400">
                        {r.resource_code} • {r.district_name}
                      </div>
                    </div>
                  </div>
                  <span className={`rounded-full border px-2 py-0.5 text-[10px] ${statusBadgeClass(r.status)}`}>
                    {r.status}
                  </span>
                </div>

                <div className="mt-2.5 flex flex-wrap gap-1.5">
                  <Badge variant="cyan">{r.category}</Badge>
                  {r.is_demo_data && <Badge variant="demo">DEMO DATA</Badge>}
                </div>

                <div className="mt-3 space-y-1 text-xs text-slate-300">
                  <div className="flex justify-between">
                    <span className="text-slate-400">Available Capacity</span>
                    <span className="font-mono font-semibold text-teal-300">
                      {r.available_capacity} / {r.capacity} ({pct}%)
                    </span>
                  </div>
                  <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
                    <div className="h-full rounded-full bg-teal-400" style={{ width: `${pct}%` }} />
                  </div>
                  <div className="pt-1 text-[11px] text-slate-400">
                    <div>Contact: {r.contact_info}</div>
                    <div>Coords: {r.latitude.toFixed(4)}°N, {r.longitude.toFixed(4)}°E</div>
                  </div>
                </div>
              </div>

              <div className="flex justify-end gap-1.5 border-t border-slate-800/80 pt-2.5">
                <Button variant="ghost" size="sm" onClick={() => openEdit(r)}>
                  <Edit2 className="h-3.5 w-3.5" /> Edit
                </Button>
                <Button variant="danger" size="sm" onClick={() => setDeleteTarget(r)}>
                  <Trash2 className="h-3.5 w-3.5" /> Remove
                </Button>
              </div>
            </Card>
          );
        })}
      </div>

      {/* Add / Edit Modal */}
      {modalOpen && (
        <div className="fixed inset-0 z-[1500] flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm">
          <div className="max-h-[92vh] w-full max-w-3xl overflow-y-auto rounded-2xl border border-teal-400/30 bg-[#081229] p-6 shadow-2xl">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="font-display text-lg font-bold text-slate-50">
                {editingId ? "Edit Emergency Facility" : "Add Emergency Facility"}
              </h2>
              <button type="button" onClick={() => setModalOpen(false)} className="text-slate-400 hover:text-white">
                <X className="h-5 w-5" />
              </button>
            </div>
            <form onSubmit={handleSubmit} className="grid grid-cols-1 gap-4 lg:grid-cols-2">
              <div className="space-y-3">
                <div>
                  <label className="mb-1 block text-xs text-slate-300">Facility Name *</label>
                  <input
                    required
                    minLength={3}
                    value={form.name}
                    onChange={(e) => setForm({ ...form, name: e.target.value })}
                    className="holo-input"
                  />
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="mb-1 block text-xs text-slate-300">Category</label>
                    <select
                      value={form.category}
                      onChange={(e) => setForm({ ...form, category: e.target.value as ResourceCategory })}
                      className="holo-select w-full"
                    >
                      {RES_CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
                    </select>
                  </div>
                  <div>
                    <label className="mb-1 block text-xs text-slate-300">Status</label>
                    <select
                      value={form.status}
                      onChange={(e) => setForm({ ...form, status: e.target.value as ResourceStatus })}
                      className="holo-select w-full"
                    >
                      {RES_STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
                    </select>
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="mb-1 block text-xs text-slate-300">Latitude *</label>
                    <input
                      required
                      type="number"
                      step="any"
                      value={form.latitude}
                      onChange={(e) => setForm({ ...form, latitude: e.target.value })}
                      className="holo-input font-mono"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs text-slate-300">Longitude *</label>
                    <input
                      required
                      type="number"
                      step="any"
                      value={form.longitude}
                      onChange={(e) => setForm({ ...form, longitude: e.target.value })}
                      className="holo-input font-mono"
                    />
                  </div>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <div>
                    <label className="mb-1 block text-xs text-slate-300">Total Capacity</label>
                    <input
                      type="number"
                      min={0}
                      value={form.capacity}
                      onChange={(e) => setForm({ ...form, capacity: e.target.value })}
                      className="holo-input font-mono"
                    />
                  </div>
                  <div>
                    <label className="mb-1 block text-xs text-slate-300">Available Capacity</label>
                    <input
                      type="number"
                      min={0}
                      value={form.available_capacity}
                      onChange={(e) => setForm({ ...form, available_capacity: e.target.value })}
                      className="holo-input font-mono"
                    />
                  </div>
                </div>
                <div>
                  <label className="mb-1 block text-xs text-slate-300">Contact Details</label>
                  <input
                    value={form.contact_info}
                    onChange={(e) => setForm({ ...form, contact_info: e.target.value })}
                    className="holo-input"
                  />
                </div>
                <div>
                  <label className="mb-1 block text-xs text-slate-300">Address / Notes</label>
                  <input
                    value={form.address}
                    onChange={(e) => setForm({ ...form, address: e.target.value })}
                    className="holo-input"
                  />
                </div>
              </div>
              <div className="flex flex-col justify-between space-y-3">
                <GeoShieldMap
                  districts={districts}
                  incidents={[]}
                  resources={[]}
                  compact
                  heightClass="h-[310px]"
                  selectableLocation={{ lat: parseFloat(form.latitude) || 16.52, lon: parseFloat(form.longitude) || 80.63 }}
                  onSelectLocation={(lat, lon) =>
                    setForm((prev) => ({ ...prev, latitude: String(lat), longitude: String(lon) }))
                  }
                />
                <div className="flex justify-end gap-2">
                  <Button type="button" variant="ghost" onClick={() => setModalOpen(false)}>Cancel</Button>
                  <Button type="submit">{editingId ? "Update Facility" : "Save Facility"}</Button>
                </div>
              </div>
            </form>
          </div>
        </div>
      )}

      {deleteTarget && (
        <div className="fixed inset-0 z-[1500] flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm">
          <Card className="w-full max-w-md space-y-4 border-red-500/40 bg-[#0b1224]">
            <h3 className="font-display text-base font-bold text-red-300">Confirm Resource Removal</h3>
            <p className="text-xs text-slate-300">Remove <strong>{deleteTarget.name}</strong> from emergency resource registry?</p>
            <div className="flex justify-end gap-2">
              <Button variant="ghost" size="sm" onClick={() => setDeleteTarget(null)}>Cancel</Button>
              <Button variant="danger" size="sm" onClick={confirmDelete}>Confirm Delete</Button>
            </div>
          </Card>
        </div>
      )}
    </div>
  );
};
