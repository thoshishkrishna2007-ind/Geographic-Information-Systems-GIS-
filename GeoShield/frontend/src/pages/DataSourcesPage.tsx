import React, { useEffect, useState } from "react";
import { Database, ExternalLink, RefreshCw, ShieldCheck } from "lucide-react";
import { api } from "@/lib/api";
import type { DataSourceInfo } from "@/types/geoshield";
import { Badge, Button, Card, SectionHeader } from "@/components/ui/primitives";

export const DataSourcesPage: React.FC = () => {
  const [sources, setSources] = useState<DataSourceInfo[]>([]);
  const [usgs, setUsgs] = useState<any>(null);
  const [checking, setChecking] = useState(false);

  const loadSources = async () => {
    const res = await api.getDataSources();
    setSources(res.sources || []);
  };

  const checkUsgs = async () => {
    setChecking(true);
    try {
      const res = await api.getUsgsEarthquakes();
      setUsgs(res);
    } finally {
      setChecking(false);
    }
  };

  useEffect(() => {
    loadSources();
    checkUsgs();
  }, []);

  return (
    <div className="space-y-5">
      <SectionHeader
        title="Open Geographic Data Sources & Licensing"
        subtitle="Verified free and open-source GIS datasets, satellite feeds, attribution compliance, and offline local fallback guarantees"
        action={
          <Button variant="secondary" size="sm" onClick={checkUsgs} disabled={checking}>
            <RefreshCw className={`h-3.5 w-3.5 ${checking ? "animate-spin" : ""}`} />
            Test Live USGS Feed
          </Button>
        }
      />

      {/* Live Feed Verification Card */}
      <Card className="border-cyan-500/30">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-cyan-400" />
              <h2 className="font-display text-sm font-semibold text-slate-100">
                External Live Feed Status — USGS Earthquake Hazards GeoJSON
              </h2>
            </div>
            <p className="mt-1 text-xs text-slate-400">
              {usgs?.live_status === "connected"
                ? `Connected to live USGS GeoJSON feed (${usgs.count} recent India/Bay of Bengal events retrieved).`
                : usgs?.message || "Checking external connectivity..."}
            </p>
          </div>
          <Badge variant={usgs?.live_status === "connected" ? "cyan" : "demo"}>
            {usgs?.live_status === "connected" ? "LIVE CONNECTED" : "LOCAL FALLBACK ACTIVE"}
          </Badge>
        </div>
      </Card>

      {/* Catalog Grid */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
        {sources.map((s) => (
          <Card key={s.id} className="flex flex-col justify-between space-y-3 p-4">
            <div>
              <div className="flex items-start justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Database className="h-4 w-4 shrink-0 text-cyan-400" />
                  <h3 className="text-sm font-semibold text-slate-100">{s.name}</h3>
                </div>
                <Badge variant={s.credentials_required ? "violet" : "cyan"}>
                  {s.credentials_required ? "Optional Login" : "Open Access"}
                </Badge>
              </div>
              <div className="mt-1 text-[11px] font-medium text-teal-300">{s.category}</div>
              <div className="mt-2.5 space-y-1.5 text-[11px] text-slate-300">
                <div><span className="text-slate-400">Integration:</span> {s.integration_mode}</div>
                <div><span className="text-slate-400">License:</span> {s.license}</div>
                <div><span className="text-slate-400">Attribution:</span> {s.attribution}</div>
                <div><span className="text-slate-400">Local Fallback:</span> {s.local_fallback}</div>
                <div className="text-slate-400">{s.usage_policy}</div>
              </div>
            </div>
            <div className="border-t border-slate-800 pt-2.5">
              <a
                href={s.url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1 text-xs font-medium text-cyan-400 hover:underline"
              >
                Official Source & Terms <ExternalLink className="h-3 w-3" />
              </a>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
};
