import React, { useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, FileUp, History, MapPin, UploadCloud } from "lucide-react";
import { api } from "@/lib/api";
import type { DatasetHistoryItem } from "@/types/geoshield";
import { Badge, Button, Card, SectionHeader } from "@/components/ui/primitives";
import { formatDateTime, statusBadgeClass } from "@/lib/utils";

const MAPPABLE_FIELDS = [
  { key: "name", label: "Incident Name" },
  { key: "category", label: "Hazard Category" },
  { key: "latitude", label: "Latitude (Required)" },
  { key: "longitude", label: "Longitude (Required)" },
  { key: "district_name", label: "District Name" },
  { key: "severity", label: "Severity" },
  { key: "status", label: "Status" },
  { key: "occurred_at", label: "Timestamp / Date" },
  { key: "description", label: "Description" },
  { key: "affected_population", label: "Affected Population" },
];

export const DataImportPage: React.FC<{ onNavigate: (tab: string) => void }> = ({ onNavigate }) => {
  const [history, setHistory] = useState<DatasetHistoryItem[]>([]);
  const [previewData, setPreviewData] = useState<any>(null);
  const [mapping, setMapping] = useState<Record<string, string | null>>({});
  const [sourceLabel, setSourceLabel] = useState("Imported Geographic Dataset");
  const [markAsDemo, setMarkAsDemo] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<any>(null);

  const loadHistory = async () => {
    const items = await api.getDatasets();
    setHistory(items || []);
  };

  useEffect(() => {
    loadHistory();
  }, []);

  const handleFileChange = async (file: File | undefined) => {
    if (!file) return;
    setUploading(true);
    setError(null);
    setResult(null);
    try {
      const res = await api.uploadDataset(file);
      setPreviewData(res);
      setMapping(res.detected_mapping || {});
      setSourceLabel(`Imported: ${res.filename}`);
      await loadHistory();
    } catch (err: any) {
      setError(err.message || "Failed to upload dataset.");
      setPreviewData(null);
    } finally {
      setUploading(false);
    }
  };

  const handleConfirm = async () => {
    if (!previewData) return;
    setConfirming(true);
    setError(null);
    try {
      const res = await api.confirmDataset(previewData.dataset_id, {
        field_mapping: mapping,
        data_source_label: sourceLabel,
        mark_as_demo: markAsDemo,
      });
      setResult(res);
      setPreviewData(null);
      await loadHistory();
    } catch (err: any) {
      setError(err.message || "Failed to confirm import.");
    } finally {
      setConfirming(false);
    }
  };

  return (
    <div className="space-y-5">
      <SectionHeader
        title="Geographic Data Import"
        subtitle="Upload CSV, GeoJSON, JSON, or Shapefile ZIP archives with automatic column detection, geometry/coordinate validation, field mapping, and live GIS map persistence"
      />

      {/* Upload Dropzone */}
      <Card className="border-dashed border-cyan-400/40 bg-[#08152f]/70 text-center">
        <div className="mx-auto flex max-w-xl flex-col items-center py-6">
          <div className="rounded-2xl border border-cyan-400/35 bg-cyan-500/10 p-3.5 text-cyan-300">
            <UploadCloud className="h-8 w-8" />
          </div>
          <h2 className="mt-3 font-display text-base font-semibold text-slate-100">
            Upload Geospatial Dataset
          </h2>
          <p className="mt-1 text-xs text-slate-400">
            Supported formats: <strong>.csv</strong>, <strong>.geojson</strong>, <strong>.json</strong>, and{" "}
            <strong>.zip</strong> (ESRI Shapefile archive). Max size: 15 MB. Sample files are available in{" "}
            <code className="text-cyan-300">data/sample/</code>.
          </p>
          <label className="mt-4 inline-flex cursor-pointer items-center gap-2 rounded-lg bg-gradient-to-r from-cyan-500 to-teal-500 px-5 py-2.5 text-xs font-semibold text-slate-950 shadow-holo-sm hover:from-cyan-400 hover:to-teal-400">
            <FileUp className="h-4 w-4" />
            {uploading ? "Parsing & Validating..." : "Choose Geospatial File"}
            <input
              type="file"
              accept=".csv,.geojson,.json,.zip"
              className="hidden"
              disabled={uploading}
              onChange={(e) => handleFileChange(e.target.files?.[0])}
            />
          </label>
        </div>
      </Card>

      {error && (
        <div className="flex items-start gap-2 rounded-xl border border-red-500/40 bg-red-950/30 p-3.5 text-xs text-red-200">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-red-400" />
          <div>{error}</div>
        </div>
      )}

      {result && (
        <Card className="border-emerald-500/40 bg-emerald-950/20">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-2.5 text-emerald-200">
              <CheckCircle2 className="h-5 w-5 text-emerald-400" />
              <div>
                <div className="text-sm font-semibold">
                  Import Complete — {result.imported_rows} record(s) saved to GeoShield database
                </div>
                <div className="text-xs text-emerald-200/80">
                  File: {result.filename} • Errors skipped: {result.error_rows} • District risk scores updated automatically.
                </div>
              </div>
            </div>
            <Button size="sm" onClick={() => onNavigate("map")}>
              <MapPin className="h-3.5 w-3.5" /> View Imported Data on GIS Map
            </Button>
          </div>
        </Card>
      )}

      {/* Step 2: Preview, Validation Diagnostics & Field Mapping */}
      {previewData && (
        <Card className="space-y-4 border-cyan-400/40">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-3">
            <div>
              <h2 className="font-display text-base font-bold text-cyan-200">
                Validation Preview: {previewData.filename}
              </h2>
              <p className="text-xs text-slate-400">
                Format: {previewData.file_format} • Parsed Rows: {previewData.total_rows} • Valid Coordinates:{" "}
                <strong className="text-emerald-300">{previewData.valid_coordinate_rows}</strong> • Errors:{" "}
                <strong className="text-red-300">{previewData.error_count}</strong>
              </p>
            </div>
            <Badge variant="cyan">{previewData.columns.length} Columns Detected</Badge>
          </div>

          {/* Warnings & Errors */}
          {(previewData.warnings?.length > 0 || previewData.errors?.length > 0) && (
            <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
              {previewData.warnings?.length > 0 && (
                <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-200">
                  <div className="mb-1 font-semibold">Validation Warnings ({previewData.warnings.length})</div>
                  <ul className="list-disc space-y-0.5 pl-4 text-[11px]">
                    {previewData.warnings.slice(0, 6).map((w: string, i: number) => (
                      <li key={i}>{w}</li>
                    ))}
                  </ul>
                </div>
              )}
              {previewData.errors?.length > 0 && (
                <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-xs text-red-200">
                  <div className="mb-1 font-semibold">Validation Errors ({previewData.errors.length})</div>
                  <ul className="list-disc space-y-0.5 pl-4 text-[11px]">
                    {previewData.errors.slice(0, 6).map((err: any, i: number) => (
                      <li key={i}>Row {err.row}: {err.message}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          )}

          {/* Field Mapping */}
          <div>
            <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-300">
              Map Geographic & Attribute Fields
            </h3>
            <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
              {MAPPABLE_FIELDS.map((f) => (
                <div key={f.key}>
                  <label className="mb-1 block text-[11px] text-slate-400">{f.label}</label>
                  <select
                    value={mapping[f.key] || ""}
                    onChange={(e) => setMapping({ ...mapping, [f.key]: e.target.value || null })}
                    className="holo-select w-full text-xs"
                  >
                    <option value="">— Unmapped —</option>
                    {previewData.columns.map((c: string) => (
                      <option key={c} value={c}>{c}</option>
                    ))}
                  </select>
                </div>
              ))}
            </div>
          </div>

          {/* Preview Records Table */}
          <div>
            <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-300">
              Record Preview (First {previewData.preview.length} Rows)
            </h3>
            <div className="max-h-56 overflow-auto rounded-lg border border-slate-800">
              <table className="w-full text-left text-[11px]">
                <thead className="sticky top-0 bg-[#071127] text-slate-400">
                  <tr>
                    {previewData.columns.slice(0, 8).map((c: string) => (
                      <th key={c} className="px-3 py-2">{c}</th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/70">
                  {previewData.preview.map((row: any, idx: number) => (
                    <tr key={idx}>
                      {previewData.columns.slice(0, 8).map((c: string) => (
                        <td key={c} className="max-w-[180px] truncate px-3 py-1.5 text-slate-200">
                          {row[c] !== null && row[c] !== undefined ? String(row[c]) : "—"}
                        </td>
                      ))}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Confirm Bar */}
          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-800 pt-3">
            <div className="flex flex-wrap items-center gap-3">
              <input
                value={sourceLabel}
                onChange={(e) => setSourceLabel(e.target.value)}
                placeholder="Data source attribution label"
                className="holo-input w-64 text-xs"
              />
              <label className="flex items-center gap-1.5 text-xs text-slate-300">
                <input
                  type="checkbox"
                  checked={markAsDemo}
                  onChange={(e) => setMarkAsDemo(e.target.checked)}
                  className="accent-amber-400"
                />
                Tag imported records as DEMO DATA
              </label>
            </div>
            <div className="flex gap-2">
              <Button variant="ghost" size="sm" onClick={() => setPreviewData(null)}>Discard</Button>
              <Button size="sm" onClick={handleConfirm} disabled={confirming}>
                {confirming ? "Importing..." : "Confirm & Import to Database"}
              </Button>
            </div>
          </div>
        </Card>
      )}

      {/* Import History */}
      <Card>
        <div className="mb-3 flex items-center gap-2">
          <History className="h-4 w-4 text-cyan-400" />
          <h2 className="font-display text-base font-semibold text-slate-100">Import History</h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400">
                <th className="py-2">File</th>
                <th className="py-2">Format</th>
                <th className="py-2 text-center">Total Rows</th>
                <th className="py-2 text-center">Imported</th>
                <th className="py-2 text-center">Errors</th>
                <th className="py-2">Status</th>
                <th className="py-2 text-right">Uploaded At</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {history.map((h) => (
                <tr key={h.id}>
                  <td className="py-2.5 font-medium text-slate-100">{h.filename}</td>
                  <td className="py-2.5"><Badge variant="cyan">{h.file_format}</Badge></td>
                  <td className="py-2.5 text-center font-mono">{h.total_rows}</td>
                  <td className="py-2.5 text-center font-mono text-emerald-300">{h.imported_rows}</td>
                  <td className="py-2.5 text-center font-mono text-red-300">{h.error_rows}</td>
                  <td className="py-2.5">
                    <span className={`rounded-full border px-2 py-0.5 text-[10px] ${statusBadgeClass(h.status)}`}>
                      {h.status}
                    </span>
                  </td>
                  <td className="py-2.5 text-right text-slate-400">{formatDateTime(h.created_at)}</td>
                </tr>
              ))}
              {!history.length && (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-400">
                    No external datasets imported yet. Upload a CSV, GeoJSON, JSON, or Shapefile ZIP above.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};
