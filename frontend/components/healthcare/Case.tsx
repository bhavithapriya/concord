import clsx from "clsx";
import { Status } from "@/components/ui/Status";
import { maskField } from "@/lib/mask";
import type { AgentRun, FieldComparison, FieldState, Outcome, Thresholds } from "@/lib/types";
import { similarity } from "@/lib/similarity";

const FS: Record<FieldState, ["ok" | "warn" | "err" | "info", string]> = { match: ["ok", "Match"], partial: ["warn", "Partial"], conflict: ["err", "Conflict"], missing: ["info", "Missing"] };
export const FieldChip = ({ s }: { s: FieldState }) => <Status tone={FS[s][0]}>{FS[s][1]}</Status>;
export const OutcomeChip = ({ o }: { o: Outcome }) => <Status tone={o === "MATCH" ? "ok" : o === "REVIEW" ? "warn" : "info"}>{o}</Status>;
export function TierChip({ c, t }: { c: number; t: Thresholds }) {
  return c >= t.match ? <Status tone="ok">High confidence</Status> : c >= t.reject ? <Status tone="warn">Needs review</Status> : <Status tone="err">No match likely</Status>;
}
export function ConfidenceBar({ value, t }: { value: number; t: Thresholds }) {
  return (
    <div>
      <div role="img" aria-label={`Confidence ${value} percent. Auto-reject below ${t.reject}, auto-match from ${t.match}.`} className="relative my-3 h-2 rounded bg-line">
        <i className="absolute inset-y-0 left-0 rounded bg-action" style={{ width: `${value}%` }} />
        {[t.reject, t.match].map((x) => <u key={x} className="absolute -bottom-[3px] -top-[3px] w-0.5 bg-mute no-underline" style={{ left: `${x}%` }} />)}
      </div>
      <div className="flex justify-between text-[11px] text-mute"><span>0</span><span>{t.reject}</span><span>{t.match}</span><span>100</span></div>
    </div>
  );
}
export function RecordCard({ side, id, fields, revealed }: { side: "a" | "b"; id: string; fields: FieldComparison[]; revealed: boolean }) {
  return (
    <section className="panel overflow-hidden">
      <div className="flex items-center justify-between border-b border-line p-3.5"><h3 className="font-semibold">Hospital {side === "a" ? "A" : "B"}</h3><span className="text-xs text-mute">{id}</span></div>
      {fields.map((f) => (
        <div key={f.label} className={clsx("grid grid-cols-[92px_1fr_auto] items-center gap-2 border-b border-line px-3.5 py-3 last:border-0", f.state === "conflict" && "bg-errbg", f.state === "partial" && "bg-warnbg")}>
          <span className="text-mute">{f.label}</span><span>{revealed ? f[side] : maskField(f.label, f[side])}</span>{side === "a" ? <FieldChip s={f.state} /> : <span />}
        </div>))}
    </section>
  );
}
export function FactorList({ fields, recommendation }: { fields: FieldComparison[]; recommendation: string }) {
  const W = { match: "matches", partial: "partially matches", conflict: "differs", missing: "is missing in one record" } as const;
  return (
    <ul className="divide-y divide-line">
      {fields.map((f) => <li key={f.label} className="flex items-center gap-3 px-4 py-3"><FieldChip s={f.state} /><div className="flex-1">{f.label} {W[f.state]}<div className="text-xs text-mute">Text similarity {similarity(f)}%</div></div><div aria-hidden className="h-2 w-20 rounded bg-line"><i className="block h-full rounded bg-action" style={{ width: `${similarity(f)}%` }} /></div></li>)}
      <li className="px-4 py-3"><b>Recommendation</b><div className="text-xs text-mute">{recommendation}</div></li>
    </ul>
  );
}
export function AnalysisPanel({ run }: { run: AgentRun }) {
  return (
    <section className="panel">
      <div className="flex items-center justify-between border-b border-line p-3.5"><h3 className="font-semibold">AI-assisted analysis</h3><span className="text-xs text-mute">Run {run.id} · {run.completedAt}</span></div>
      <ul className="divide-y divide-line">{run.steps.map((s) => <li key={s.name} className="flex items-start justify-between gap-3 px-4 py-3"><div>{s.name}<div className="text-xs text-mute">{s.summary}</div></div>{s.status === "Failed" ? <Status tone="err">Failed</Status> : s.status === "Completed" ? <span>Completed</span> : <span className="text-mute">Skipped</span>}</li>)}</ul>
      <p className="border-t border-line p-3.5 text-xs text-mute">Model {run.model} · orchestrated by {run.orchestrator} · prompt {run.promptVersion}. Demo values. This is evidence for a reviewer, not a decision.</p>
    </section>
  );
}
export function recommendation(conf: number, conflict: boolean, t: Thresholds): string {
  if (conflict) return "Manual verification required. Check the conflicting fields against source records before deciding.";
  if (conf >= t.match) return "Evidence is strong. Confirm if the partial matches are acceptable.";
  if (conf >= t.reject) return "Evidence is moderate. Verify missing or partial fields before confirming.";
  return "Evidence is weak. Do not confirm without additional identifiers.";
}
export function HospitalNetwork({ reviewCount, records, resources }: { reviewCount: number; records: number; resources: number }) {
  const box = "fill-surf stroke-line";
  return (
    <svg viewBox="0 0 640 270" width="100%" role="img" aria-label={`Hospital A sends ${records} records to CONCORD. CONCORD sends ${resources} resources to Hospital B. ${reviewCount} cases wait in human review.`} className="text-ink">
      <rect className={box} x="14" y="72" width="160" height="96" rx="8" /><rect className={box} x="466" y="72" width="160" height="96" rx="8" />
      <g fill="currentColor" fontSize="13"><text x="30" y="104" fontWeight="600">Hospital A</text><text x="482" y="104" fontWeight="600">Hospital B</text></g>
      <g fill="var(--tx2)" fontSize="11"><text x="30" y="124">Source · FHIR R4 ready</text><text x="30" y="144">Connected</text><text x="482" y="124">Destination · FHIR R4</text><text x="482" y="144">Connected</text><text x="212" y="142" textAnchor="middle">records in</text><text x="428" y="142" textAnchor="middle">resources out</text><text x="320" y="244" textAnchor="middle">{reviewCount} cases waiting</text></g>
      <g fill="currentColor" fontSize="13" fontWeight="600" textAnchor="middle"><text x="212" y="106">{records.toLocaleString()}</text><text x="428" y="106">{resources}</text><text x="320" y="228">Human review</text></g>
      <path d="M174 120H250M390 120H466" stroke="var(--accent)" strokeWidth="2" strokeDasharray="6 8" fill="none" className="motion-safe:animate-[dash_1.2s_linear_infinite]" />
      <path d="M320 180V208" stroke="var(--warn)" strokeWidth="2" strokeDasharray="6 8" fill="none" className="motion-safe:animate-[dash_1.2s_linear_infinite]" />
      <rect className={box} x="250" y="208" width="140" height="44" rx="8" /><rect fill="var(--hub)" x="250" y="60" width="140" height="120" rx="10" />
      <g fill="var(--hubtx)" textAnchor="middle" fontSize="11"><text x="320" y="94" fontSize="14" fontWeight="600" letterSpacing="1">CONCORD</text><text x="320" y="120">Resolve · Review</text><text x="320" y="138">Transform · Validate</text><text x="320" y="156">Exchange</text></g>
    </svg>
  );
}
