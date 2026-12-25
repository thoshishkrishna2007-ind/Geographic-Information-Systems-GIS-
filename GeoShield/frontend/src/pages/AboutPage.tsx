import React from "react";
import { Award, Cpu, Globe2, GraduationCap, Layers, ShieldCheck } from "lucide-react";
import { Badge, Card, SectionHeader } from "@/components/ui/primitives";

export const AboutPage: React.FC = () => {
  return (
    <div className="space-y-5">
      <SectionHeader
        title="About GeoShield"
        subtitle="Geospatial Disaster Intelligence & Emergency Response Platform — Academic Full-Stack GIS Project"
      />

      {/* Student & Institution Dossier */}
      <Card className="border-cyan-400/35 bg-gradient-to-br from-[#0b1838]/90 via-[#09132b]/90 to-[#11173a]/90">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-2">
            <Badge variant="cyan">B.Tech Academic Project</Badge>
            <h2 className="font-display text-2xl font-bold text-slate-50">
              GeoShield — GIS Disaster Intelligence & Emergency Response Platform
            </h2>
            <p className="max-w-2xl text-sm text-slate-300">
              A complete open-source geospatial command centre engineered to integrate spatial
              incident tracking, explainable disaster risk classification, spherical DBSCAN hotspot
              clustering, emergency resource coordination, geographic dataset ingestion, and
              automated publication-grade reporting.
            </p>
          </div>
          <div className="rounded-xl border border-cyan-400/25 bg-[#050c1d]/90 p-4 text-xs">
            <div className="mb-2 flex items-center gap-2 font-semibold text-cyan-300">
              <GraduationCap className="h-4 w-4" /> Academic Submission Details
            </div>
            <div className="space-y-1 text-slate-300">
              <div><span className="text-slate-400">Student Name:</span> <strong>V. Thoshish Krishna</strong></div>
              <div><span className="text-slate-400">Roll Number:</span> <strong className="font-mono">258P1A05G4</strong></div>
              <div><span className="text-slate-400">Branch & Year:</span> B.Tech CSE — Second Year</div>
              <div><span className="text-slate-400">Institution:</span> Aditya College of Engineering, Madanapalle</div>
              <div><span className="text-slate-400">Domain:</span> GIS, Disaster Management & Emergency Response</div>
            </div>
          </div>
        </div>
      </Card>

      {/* Architecture & Stack Highlights */}
      <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
        {[
          {
            icon: Globe2,
            title: "Regional Demonstration Scope",
            body: "Demonstrated on Andhra Pradesh and the Krishna–Godavari delta basin covering Vijayawada, Guntur, Krishna, Eluru, Rajamahendravaram, East Godavari, West Godavari, and Konaseema with verifiable open administrative boundaries.",
          },
          {
            icon: Cpu,
            title: "Open-Source Technology Stack",
            body: "React 18 + TypeScript + Vite + Tailwind CSS + Recharts + Leaflet/React-Leaflet frontend connected to a Python FastAPI + SQLAlchemy + GeoAlchemy2 + PostgreSQL/PostGIS (with SQLite fallback) + GeoPandas + Shapely + scikit-learn + ReportLab backend.",
          },
          {
            icon: Layers,
            title: "Explainable GIS Analytics",
            body: "Transparent 0–100 multi-factor risk scoring with configurable weights, explicit handling of missing environmental telemetry without fabrication, and Haversine DBSCAN spatial clustering.",
          },
          {
            icon: ShieldCheck,
            title: "Data Integrity & Licensing",
            body: "Uses exclusively free open data sources (OpenStreetMap, NASA GIBS, Natural Earth, geoBoundaries, USGS, NDMA, India-WRIS). All synthetic demonstration incidents and resources are explicitly flagged as DEMO DATA.",
          },
          {
            icon: Award,
            title: "End-to-End Verification",
            body: "Backed by automated Pytest unit/integration test suites covering CRUD, coordinate bounds, GeoJSON/CSV import validation, DBSCAN clustering, risk thresholds, and PDF generation.",
          },
        ].map((item) => {
          const Icon = item.icon;
          return (
            <Card key={item.title} className="space-y-2 p-4">
              <div className="flex items-center gap-2 text-cyan-300">
                <Icon className="h-4 w-4" />
                <h3 className="font-display text-sm font-semibold text-slate-100">{item.title}</h3>
              </div>
              <p className="text-xs leading-relaxed text-slate-300">{item.body}</p>
            </Card>
          );
        })}
      </div>
    </div>
  );
};
