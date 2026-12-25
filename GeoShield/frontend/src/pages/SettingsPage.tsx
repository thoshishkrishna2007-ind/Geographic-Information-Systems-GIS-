import React, { useEffect, useState } from "react";
import { Database, RefreshCw, RotateCcw, Server, Shield } from "lucide-react";
import { api } from "@/lib/api";
import { Badge, Button, Card, SectionHeader } from "@/components/ui/primitives";
import { formatDateTime } from "@/lib/utils";

export const SettingsPage: React.FC = () => {
  const [health, setHealth] = useState<any>(null);
  const [logs, setLogs] = useState<any[]>([]);
  const [msg, setMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = async () => {
    const [h, l] = await Promise.all([api.getHealth(), api.getAuditLogs(30)]);
    setHealth(h);
    setLogs(l || []);
  };

  useEffect(() => {
    load();
  }, []);

  const handleReseed = async () => {
    setBusy(true);
    setMsg(null);
    try {
      const res = await api.reseedDemo();
      setMsg(`Demo verification complete. Added: ${JSON.stringify(res.added)}`);
      await load();
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5">
      <SectionHeader
        title="Platform Settings & System Diagnostics"
        subtitle="Database engine status, PostGIS/SQLite runtime configuration, demonstration data verification, and immutable audit trail"
        action={
          <Button variant="secondary" size="sm" onClick={load}>
            <RefreshCw className="h-3.5 w-3.5" /> Refresh Diagnostics
          </Button>
        }
      />

      {msg && (
        <div className="rounded-lg border border-cyan-500/35 bg-cyan-500/10 px-4 py-2 text-xs text-cyan-200">
          {msg}
        </div>
      )}

      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        <Card className="space-y-3">
          <div className="flex items-center gap-2">
            <Server className="h-4 w-4 text-cyan-400" />
            <h2 className="font-display text-base font-semibold text-slate-100">
              Backend & Database Runtime
            </h2>
          </div>
          {health && (
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div className="rounded-lg border border-slate-800 bg-[#060e20] p-3">
                <div className="text-slate-400">API Status</div>
                <div className="mt-1 font-mono font-bold text-emerald-300 uppercase">{health.status}</div>
              </div>
              <div className="rounded-lg border border-slate-800 bg-[#060e20] p-3">
                <div className="text-slate-400">Database Engine</div>
                <div className="mt-1 font-mono font-bold text-cyan-300">{health.database_dialect}</div>
              </div>
              <div className="rounded-lg border border-slate-800 bg-[#060e20] p-3">
                <div className="text-slate-400">Mapped Districts</div>
                <div className="mt-1 font-mono text-base font-bold text-slate-100">{health.counts?.districts}</div>
              </div>
              <div className="rounded-lg border border-slate-800 bg-[#060e20] p-3">
                <div className="text-slate-400">Incidents / Resources</div>
                <div className="mt-1 font-mono text-base font-bold text-slate-100">
                  {health.counts?.incidents} / {health.counts?.resources}
                </div>
              </div>
            </div>
          )}
          <div className="text-[11px] text-slate-400">
            API Endpoint: <code className="text-cyan-300">{api.baseUrl}</code> • OpenAPI Swagger:{" "}
            <a href="http://127.0.0.1:8000/docs" target="_blank" rel="noreferrer" className="text-cyan-400 underline">
              /docs
            </a>
          </div>
        </Card>

        <Card className="space-y-3">
          <div className="flex items-center gap-2">
            <Database className="h-4 w-4 text-teal-400" />
            <h2 className="font-display text-base font-semibold text-slate-100">
              Demonstration Data & Security Controls
            </h2>
          </div>
          <p className="text-xs leading-relaxed text-slate-300">
            GeoShield runs with PostgreSQL + PostGIS (via <code className="text-cyan-300">DATABASE_URL</code> and{" "}
            <code className="text-cyan-300">docker-compose.yml</code>) or local SQLite fallback with automatic
            Shapely spatial matching. Optional API key protection is configurable via the{" "}
            <code className="text-cyan-300">GEOSHIELD_API_KEY</code> environment variable (zero hardcoded secrets).
          </p>
          <div className="flex flex-wrap gap-2 pt-1">
            <Button variant="secondary" size="sm" onClick={handleReseed} disabled={busy}>
              <RotateCcw className="h-3.5 w-3.5" /> Verify / Restore Demo Seed
            </Button>
          </div>
        </Card>
      </div>

      {/* Audit Log */}
      <Card>
        <div className="mb-3 flex items-center gap-2">
          <Shield className="h-4 w-4 text-violet-400" />
          <h2 className="font-display text-base font-semibold text-slate-100">
            Database Audit Trail (Recent 30 Actions)
          </h2>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-800 text-slate-400">
                <th className="py-2">Action</th>
                <th className="py-2">Entity</th>
                <th className="py-2">Actor</th>
                <th className="py-2">Details</th>
                <th className="py-2 text-right">Timestamp</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/70">
              {logs.map((l) => (
                <tr key={l.id}>
                  <td className="py-2"><Badge variant="violet">{l.action}</Badge></td>
                  <td className="py-2 text-slate-200">{l.entity_type} {l.entity_id ? `#${l.entity_id}` : ""}</td>
                  <td className="py-2 text-slate-300">{l.actor}</td>
                  <td className="max-w-xs truncate py-2 font-mono text-[11px] text-slate-400">
                    {JSON.stringify(l.details)}
                  </td>
                  <td className="py-2 text-right text-slate-400">{formatDateTime(l.created_at)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
};
