import React, { useCallback, useEffect, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import {
  AlertTriangle,
  BarChart3,
  Building2,
  Database,
  FileUp,
  Info,
  LayoutDashboard,
  Map as MapIcon,
  Menu,
  Radar,
  Settings,
  Shield,
  ShieldAlert,
  X,
} from "lucide-react";
import { api } from "@/lib/api";
import { OverviewPage } from "@/pages/OverviewPage";
import { LiveMapPage } from "@/pages/LiveMapPage";
import { IncidentsPage } from "@/pages/IncidentsPage";
import { RiskIntelligencePage } from "@/pages/RiskIntelligencePage";
import { HotspotAnalysisPage } from "@/pages/HotspotAnalysisPage";
import { ResourcesPage } from "@/pages/ResourcesPage";
import { DataImportPage } from "@/pages/DataImportPage";
import { AnalyticsReportsPage } from "@/pages/AnalyticsReportsPage";
import { DataSourcesPage } from "@/pages/DataSourcesPage";
import { SettingsPage } from "@/pages/SettingsPage";
import { AboutPage } from "@/pages/AboutPage";

const NAV_ITEMS = [
  { id: "overview", label: "Overview Dashboard", icon: LayoutDashboard },
  { id: "map", label: "Live GIS Map", icon: MapIcon },
  { id: "incidents", label: "Incident Management", icon: AlertTriangle },
  { id: "risk", label: "Risk Intelligence", icon: ShieldAlert },
  { id: "hotspots", label: "Hotspot Analysis", icon: Radar },
  { id: "resources", label: "Emergency Resources", icon: Building2 },
  { id: "import", label: "Geographic Data Import", icon: FileUp },
  { id: "analytics", label: "Analytics and Reports", icon: BarChart3 },
  { id: "datasources", label: "Data Sources", icon: Database },
  { id: "settings", label: "Settings", icon: Settings },
  { id: "about", label: "About Project", icon: Info },
] as const;

export default function App() {
  const [activeTab, setActiveTab] = useState<string>(() => {
    const params = new URLSearchParams(window.location.search);
    const t = params.get("tab");
    return t && NAV_ITEMS.some((n) => n.id === t) ? t : "overview";
  });
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [health, setHealth] = useState<any>(null);
  const [prefillCoord, setPrefillCoord] = useState<{ lat: number; lon: number } | null>(null);

  useEffect(() => {
    const url = new URL(window.location.href);
    url.searchParams.set("tab", activeTab);
    window.history.replaceState({}, "", url.toString());
  }, [activeTab]);

  useEffect(() => {
    api.getHealth().then(setHealth).catch(() => setHealth(null));
  }, [activeTab]);

  const handleQuickRegister = useCallback((lat: number, lon: number) => {
    setPrefillCoord({ lat, lon });
    setActiveTab("incidents");
  }, []);

  const clearPrefill = useCallback(() => setPrefillCoord(null), []);

  const renderPage = () => {
    switch (activeTab) {
      case "overview":
        return <OverviewPage onNavigate={setActiveTab} />;
      case "map":
        return <LiveMapPage onQuickRegisterAtCoord={handleQuickRegister} />;
      case "incidents":
        return (
          <IncidentsPage
            prefillCoord={prefillCoord}
            onClearPrefill={clearPrefill}
          />
        );
      case "risk":
        return <RiskIntelligencePage />;
      case "hotspots":
        return <HotspotAnalysisPage />;
      case "resources":
        return <ResourcesPage />;
      case "import":
        return <DataImportPage onNavigate={setActiveTab} />;
      case "analytics":
        return <AnalyticsReportsPage />;
      case "datasources":
        return <DataSourcesPage />;
      case "settings":
        return <SettingsPage />;
      case "about":
        return <AboutPage />;
      default:
        return <OverviewPage onNavigate={setActiveTab} />;
    }
  };

  const currentNav = NAV_ITEMS.find((n) => n.id === activeTab);

  return (
    <div className="flex min-h-screen text-slate-100">
      {/* Desktop Holographic Sidebar */}
      <aside className="hidden w-64 shrink-0 flex-col border-r border-cyan-500/20 bg-[#060d1f]/90 backdrop-blur-xl lg:flex">
        <div className="flex items-center gap-3 border-b border-cyan-500/20 px-5 py-4">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-cyan-400/40 bg-gradient-to-br from-cyan-500/25 to-violet-500/25 text-cyan-300 shadow-holo-sm">
            <Shield className="h-5 w-5" />
          </div>
          <div>
            <div className="font-display text-lg font-bold tracking-tight text-slate-50">
              Geo<span className="text-cyan-400">Shield</span>
            </div>
            <div className="text-[10px] uppercase tracking-widest text-slate-400">
              GIS Command Centre
            </div>
          </div>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto px-3 py-4">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setActiveTab(item.id)}
                className={`flex w-full items-center gap-2.5 rounded-lg px-3 py-2.5 text-left text-xs font-medium transition-all ${
                  active
                    ? "border border-cyan-400/35 bg-gradient-to-r from-cyan-500/20 via-teal-500/10 to-transparent text-cyan-200 shadow-holo-sm"
                    : "border border-transparent text-slate-400 hover:bg-slate-800/50 hover:text-slate-100"
                }`}
              >
                <Icon className={`h-4 w-4 ${active ? "text-cyan-300" : "text-slate-500"}`} />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="border-t border-cyan-500/15 p-4 text-[11px] text-slate-400">
          <div className="font-semibold text-slate-200">Andhra Pradesh Demo</div>
          <div>Krishna–Godavari Basin</div>
          <div className="mt-1.5 font-mono text-[10px] text-cyan-400/80">
            V. Thoshish Krishna • 258P1A05G4
          </div>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileMenuOpen && (
        <div className="fixed inset-0 z-[2000] flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-950/80 backdrop-blur-sm"
            onClick={() => setMobileMenuOpen(false)}
          />
          <aside className="relative z-10 flex w-72 flex-col border-r border-cyan-500/25 bg-[#060d1f] p-4">
            <div className="mb-4 flex items-center justify-between">
              <div className="font-display text-lg font-bold text-cyan-300">GeoShield GIS</div>
              <button type="button" onClick={() => setMobileMenuOpen(false)}>
                <X className="h-5 w-5 text-slate-300" />
              </button>
            </div>
            <nav className="space-y-1 overflow-y-auto">
              {NAV_ITEMS.map((item) => {
                const Icon = item.icon;
                const active = activeTab === item.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => {
                      setActiveTab(item.id);
                      setMobileMenuOpen(false);
                    }}
                    className={`flex w-full items-center gap-2.5 rounded-lg px-3 py-2.5 text-left text-xs font-medium ${
                      active
                        ? "border border-cyan-400/35 bg-cyan-500/15 text-cyan-200"
                        : "text-slate-300 hover:bg-slate-800/60"
                    }`}
                  >
                    <Icon className="h-4 w-4" />
                    <span>{item.label}</span>
                  </button>
                );
              })}
            </nav>
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top Command Navigation Bar */}
        <header className="sticky top-0 z-[900] flex h-14 items-center justify-between border-b border-cyan-500/20 bg-[#060e21]/85 px-4 backdrop-blur-md lg:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              className="rounded-lg border border-slate-700 p-1.5 text-slate-300 lg:hidden"
              aria-label="Open navigation"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="flex items-center gap-2 text-xs">
              <span className="hidden text-slate-500 sm:inline">GeoShield Command</span>
              <span className="hidden text-slate-600 sm:inline">/</span>
              <span className="font-semibold text-cyan-200">{currentNav?.label}</span>
            </div>
          </div>

          <div className="flex items-center gap-2.5 text-xs">
            <div className="hidden items-center gap-1.5 rounded-full border border-cyan-500/25 bg-cyan-500/10 px-3 py-1 font-mono text-[11px] text-cyan-200 sm:flex">
              <span
                className={`h-2 w-2 rounded-full ${
                  health?.status === "healthy" ? "bg-emerald-400 animate-pulse" : "bg-amber-400"
                }`}
              />
              {health?.status === "healthy"
                ? `API ONLINE • ${String(health.database_dialect || "sqlite").toUpperCase()}`
                : "CONNECTING API..."}
            </div>
          </div>
        </header>

        {/* Animated Page Container */}
        <main className="mx-auto w-full max-w-[1520px] flex-1 p-4 lg:p-6">
          <AnimatePresence mode="wait">
            <motion.div
              key={activeTab}
              initial={{ opacity: 0, y: 8 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -6 }}
              transition={{ duration: 0.18 }}
            >
              {renderPage()}
            </motion.div>
          </AnimatePresence>
        </main>
      </div>
    </div>
  );
}
