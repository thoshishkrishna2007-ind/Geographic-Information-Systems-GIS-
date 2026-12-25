import React, { useEffect, useState } from "react";
import { Calculator, Info, RefreshCw, Sliders } from "lucide-react";
import { api } from "@/lib/api";
import type { RiskAssessment, RiskRule } from "@/types/geoshield";
import { Badge, Button, Card, SectionHeader } from "@/components/ui/primitives";
import { formatDateTime, riskBadgeClass } from "@/lib/utils";

export const RiskIntelligencePage: React.FC = () => {
  const [assessments, setAssessments] = useState<RiskAssessment[]>([]);
  const [activeRuleName, setActiveRuleName] = useState<string>("");
  const [summary, setSummary] = useState<any>(null);
  const [disclaimer, setDisclaimer] = useState("");
  const [editingRule, setEditingRule] = useState(false);
  const [formRule, setFormRule] = useState<any>(null);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);

  const load = async () => {
    const res = await api.getRiskAssessments();
    setAssessments(res.assessments || []);
    setActiveRuleName((res.rule as RiskRule)?.name || "");
    setSummary(res.summary);
    setDisclaimer(res.disclaimer || "");
    setFormRule({
      weight_frequency: res.rule.weight_frequency,
      weight_severity: res.rule.weight_severity,
      weight_recency: res.rule.weight_recency,
      weight_exposure: res.rule.weight_exposure,
      weight_environmental: res.rule.weight_environmental,
      low_max: res.rule.low_max,
      moderate_max: res.rule.moderate_max,
      high_max: res.rule.high_max,
      critical_max: res.rule.critical_max,
      recency_window_days: res.rule.recency_window_days,
    });
  };

  useEffect(() => {
    load();
  }, []);

  const handleRecalculate = async () => {
    setBusy(true);
    setNotice(null);
    try {
      const res = await api.recalculateRisks();
      setAssessments(res.assessments || []);
      setSummary(res.summary);
      setNotice("All district risk classifications recalculated and persisted to the database.");
    } finally {
      setBusy(false);
    }
  };

  const handleSaveRule = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setNotice(null);
    try {
      await api.updateRiskRules(formRule);
      await load();
      setEditingRule(false);
      setNotice("Risk model weights & thresholds saved and applied across all districts.");
    } catch (err: any) {
      setNotice(`Validation error: ${err.message}`);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5">
      <SectionHeader
        title="Explainable Risk Intelligence Engine"
        subtitle={
          activeRuleName
            ? `Active Rule: ${activeRuleName} — Transparent multi-factor disaster risk scoring (0–100)`
            : "Transparent multi-factor disaster risk scoring (0–100) with explicit data availability auditing"
        }
        action={
          <>
            <Button variant="secondary" size="sm" onClick={() => setEditingRule((v) => !v)}>
              <Sliders className="h-3.5 w-3.5" />
              {editingRule ? "Hide Weights" : "Configure Weights & Thresholds"}
            </Button>
            <Button size="sm" onClick={handleRecalculate} disabled={busy}>
              <RefreshCw className={`h-3.5 w-3.5 ${busy ? "animate-spin" : ""}`} />
              Recalculate Risk Scores
            </Button>
          </>
        }
      />

      {/* Explicit Forecasting Distinction Notice */}
      <div className="flex items-start gap-3 rounded-xl border border-cyan-500/30 bg-cyan-500/10 p-3.5 text-xs text-cyan-100">
        <Info className="mt-0.5 h-4 w-4 shrink-0 text-cyan-300" />
        <div>
          <span className="font-semibold text-cyan-200">
            Historical Risk Classification vs. Disaster Forecasting:
          </span>{" "}
          {disclaimer}
        </div>
      </div>

      {notice && (
        <div className="rounded-lg border border-teal-500/35 bg-teal-500/10 px-4 py-2 text-xs text-teal-200">
          {notice}
        </div>
      )}

      {/* Tier Summary Bar */}
      {summary && (
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-5">
          {[
            { label: "Critical (70–100)", value: summary.critical_count, cls: "text-red-300" },
            { label: "High (45–69)", value: summary.high_count, cls: "text-orange-300" },
            { label: "Moderate (25–44)", value: summary.moderate_count, cls: "text-amber-300" },
            { label: "Low (0–24)", value: summary.low_count, cls: "text-cyan-300" },
            { label: "Regional Mean", value: `${summary.average_score} / 100`, cls: "text-violet-300" },
          ].map((b) => (
            <Card key={b.label} className="p-3.5 text-center">
              <div className="text-[11px] text-slate-400">{b.label}</div>
              <div className={`mt-1 font-mono text-xl font-bold ${b.cls}`}>{b.value}</div>
            </Card>
          ))}
        </div>
      )}

      {/* Configurable Weights Panel */}
      {editingRule && formRule && (
        <Card className="border-violet-500/35">
          <form onSubmit={handleSaveRule} className="space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="font-display text-base font-semibold text-violet-200">
                Configurable Risk Scoring Weights & Thresholds
              </h2>
              <Badge variant="violet">Auto-Normalized Across Available Data</Badge>
            </div>
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-5">
              {[
                { key: "weight_frequency", label: "Frequency Weight" },
                { key: "weight_severity", label: "Severity Weight" },
                { key: "weight_recency", label: "Recency Weight" },
                { key: "weight_exposure", label: "Geo Exposure Weight" },
                { key: "weight_environmental", label: "Environmental Weight" },
              ].map((w) => (
                <div key={w.key}>
                  <label className="mb-1 block text-[11px] text-slate-300">{w.label}</label>
                  <input
                    type="number"
                    step="0.05"
                    min="0"
                    max="1"
                    value={formRule[w.key]}
                    onChange={(e) => setFormRule({ ...formRule, [w.key]: parseFloat(e.target.value) || 0 })}
                    className="holo-input font-mono"
                  />
                </div>
              ))}
            </div>
            <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
              <div>
                <label className="mb-1 block text-[11px] text-slate-300">Low Max (Default 24)</label>
                <input
                  type="number"
                  value={formRule.low_max}
                  onChange={(e) => setFormRule({ ...formRule, low_max: parseFloat(e.target.value) })}
                  className="holo-input font-mono"
                />
              </div>
              <div>
                <label className="mb-1 block text-[11px] text-slate-300">Moderate Max (Default 44)</label>
                <input
                  type="number"
                  value={formRule.moderate_max}
                  onChange={(e) => setFormRule({ ...formRule, moderate_max: parseFloat(e.target.value) })}
                  className="holo-input font-mono"
                />
              </div>
              <div>
                <label className="mb-1 block text-[11px] text-slate-300">High Max (Default 69)</label>
                <input
                  type="number"
                  value={formRule.high_max}
                  onChange={(e) => setFormRule({ ...formRule, high_max: parseFloat(e.target.value) })}
                  className="holo-input font-mono"
                />
              </div>
              <div>
                <label className="mb-1 block text-[11px] text-slate-300">Recency Window (Days)</label>
                <input
                  type="number"
                  min={7}
                  max={3650}
                  value={formRule.recency_window_days}
                  onChange={(e) => setFormRule({ ...formRule, recency_window_days: parseInt(e.target.value, 10) || 90 })}
                  className="holo-input font-mono"
                />
              </div>
            </div>
            <div className="flex justify-end gap-2">
              <Button type="button" variant="ghost" size="sm" onClick={() => setEditingRule(false)}>
                Cancel
              </Button>
              <Button type="submit" size="sm" disabled={busy}>
                <Calculator className="h-3.5 w-3.5" />
                Save & Apply Formula
              </Button>
            </div>
          </form>
        </Card>
      )}

      {/* District-by-District Explainable Breakdown */}
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        {assessments.map((a) => (
          <Card key={a.district_id} className="space-y-3">
            <div className="flex flex-wrap items-start justify-between gap-2">
              <div>
                <div className="flex items-center gap-2">
                  <h3 className="font-display text-base font-bold text-slate-50">
                    {a.district_name}
                  </h3>
                  <span className="font-mono text-xs text-slate-400">{a.district_code}</span>
                </div>
                <div className="mt-0.5 text-[11px] text-slate-400">
                  Last calculated: {formatDateTime(a.last_calculated_at)} • Data Availability:{" "}
                  <strong className="text-cyan-300">
                    {a.data_availability.available_factor_count}/{a.data_availability.total_factor_count} indicators
                  </strong>
                </div>
              </div>
              <div className="text-right">
                <span
                  className={`inline-flex items-center gap-1.5 rounded-full border px-3 py-1 font-mono text-xs font-semibold ${riskBadgeClass(
                    a.risk_level
                  )}`}
                >
                  {a.risk_score.toFixed(1)} / 100 • {a.risk_level}
                </span>
              </div>
            </div>

            {/* Score Bar */}
            <div className="h-2 w-full overflow-hidden rounded-full bg-slate-800">
              <div
                className="h-full rounded-full transition-all duration-500"
                style={{
                  width: `${Math.min(100, a.risk_score)}%`,
                  background:
                    a.risk_level === "Critical"
                      ? "linear-gradient(90deg,#f97316,#ef4444)"
                      : a.risk_level === "High"
                      ? "linear-gradient(90deg,#eab308,#f97316)"
                      : a.risk_level === "Moderate"
                      ? "linear-gradient(90deg,#22d3ee,#eab308)"
                      : "linear-gradient(90deg,#06b6d4,#22d3ee)",
                }}
              />
            </div>

            {/* Contributing Factors Breakdown */}
            <div className="overflow-x-auto">
              <table className="w-full text-left text-[11px]">
                <thead>
                  <tr className="border-b border-slate-800 text-slate-400">
                    <th className="py-1.5">Contributing Factor</th>
                    <th className="py-1.5 text-center">Score</th>
                    <th className="py-1.5 text-center">Eff. Weight</th>
                    <th className="py-1.5 text-right">Contribution</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60">
                  {a.contributing_factors.map((f) => (
                    <tr key={f.factor}>
                      <td className="py-1.5 pr-2">
                        <div className="font-medium text-slate-200">{f.factor}</div>
                        <div className="text-[10px] text-slate-400">{f.note}</div>
                      </td>
                      <td className="py-1.5 text-center font-mono text-slate-200">
                        {f.available ? f.normalized_score.toFixed(1) : "N/A"}
                      </td>
                      <td className="py-1.5 text-center font-mono text-slate-400">
                        {(f.weight_applied * 100).toFixed(0)}%
                      </td>
                      <td className="py-1.5 text-right font-mono font-semibold text-cyan-300">
                        +{f.weighted_contribution.toFixed(1)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            <p className="rounded-lg border border-slate-800 bg-[#060e20]/80 p-2.5 text-[11px] leading-relaxed text-slate-300">
              {a.explanation}
            </p>
          </Card>
        ))}
      </div>
    </div>
  );
};
