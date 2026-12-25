import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function severityColor(severity: string): string {
  switch (severity) {
    case "Critical":
      return "#ef4444";
    case "High":
      return "#f97316";
    case "Moderate":
      return "#eab308";
    case "Low":
      return "#22d3ee";
    default:
      return "#38bdf8";
  }
}

export function riskBadgeClass(level: string): string {
  switch (level) {
    case "Critical":
      return "border-red-500/40 bg-red-500/15 text-red-300";
    case "High":
      return "border-orange-500/40 bg-orange-500/15 text-orange-300";
    case "Moderate":
      return "border-amber-500/40 bg-amber-500/15 text-amber-300";
    case "Low":
      return "border-cyan-500/40 bg-cyan-500/15 text-cyan-300";
    default:
      return "border-slate-600 bg-slate-800/60 text-slate-300";
  }
}

export function statusBadgeClass(status: string): string {
  switch (status) {
    case "Active":
      return "border-rose-500/40 bg-rose-500/15 text-rose-300";
    case "Monitoring":
      return "border-violet-500/40 bg-violet-500/15 text-violet-300";
    case "Contained":
      return "border-teal-500/40 bg-teal-500/15 text-teal-300";
    case "Resolved":
    case "Operational":
    case "Completed":
      return "border-emerald-500/40 bg-emerald-500/15 text-emerald-300";
    case "Limited":
    case "Partial":
      return "border-amber-500/40 bg-amber-500/15 text-amber-300";
    default:
      return "border-slate-600 bg-slate-800/70 text-slate-300";
  }
}

export function formatDateTime(iso?: string): string {
  if (!iso) return "—";
  try {
    return new Date(iso).toLocaleString("en-IN", {
      year: "numeric",
      month: "short",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
    });
  } catch {
    return iso;
  }
}
