"use client";
import { useMemo, useState } from "react";
import clsx from "clsx";
import { PageHeader } from "@/components/layout/PageHeader";
import { Modal } from "@/components/ui/Modal";
import { OutcomeChip } from "@/components/healthcare/Case";
import { DEFAULT_THRESHOLDS } from "@/lib/mock";
import { countOutcomes, POP, outcomeOf } from "@/lib/similarity";
import { useStore } from "@/lib/store";
import type { Outcome, Thresholds } from "@/lib/types";
const SECTIONS = ["Decision thresholds", "Session and security", "Privacy"] as const;
const LABELS: [keyof Thresholds, string, number, number, string][] = [["match", "Auto-match from", 50, 99, "At or above this, with no conflicting field, a case is matched automatically."], ["reject", "Auto-reject below", 5, 89, "Below this, a case is rejected automatically. Everything between goes to human review."], ["term", "Terminology ready from", 50, 99, "Mappings at or above this can be approved in bulk."]];
export default function SettingsPage() {
  const s = useStore(); const [sec, setSec] = useState<(typeof SECTIONS)[number]>("Decision thresholds");
  const admin = s.user?.role === "Administrator";
  const [d, setD] = useState<Thresholds>(s.thresholds), [ask, setAsk] = useState(false), [note, setNote] = useState("");
  const a = useMemo(() => countOutcomes(s.thresholds), [s.thresholds]), b = useMemo(() => countOutcomes(d), [d]);
  const moved = POP.filter((p) => outcomeOf(p[0], p[1], s.thresholds) !== outcomeOf(p[0], p[1], d)).length;
  const changed = (["match", "reject", "term"] as const).some((k) => d[k] !== s.thresholds[k]);
  const set = (k: keyof Thresholds, v: number) => setD((o) => { const n = { ...o, [k]: v }; if (k === "match" && n.reject > v - 10) n.reject = v - 10; if (k === "reject" && v > n.match - 10) n.reject = n.match - 10; return n; });
  const apply = () => { const t = d, n = note.trim(); setAsk(false); setNote(""); s.stepUp("change decision thresholds", () => s.setThresholds(t, n), true); };
  return (
    <>
      <PageHeader title="Settings" description="Account and system configuration." />
      <div className="grid gap-4 md:grid-cols-[210px_1fr]">
        <nav aria-label="Settings sections" className="panel h-fit py-1.5">{SECTIONS.map((x) => <button key={x} aria-current={x === sec} onClick={() => setSec(x)} className={clsx("block w-full border-l-[3px] px-3.5 py-2 text-left", x === sec ? "border-accent bg-canvas font-semibold" : "border-transparent text-mute")}>{x}</button>)}</nav>
        <section className="panel">
          <div className="border-b border-line p-3.5"><h2 className="font-semibold">{sec}</h2></div>
          {sec === "Decision thresholds" && <div className="p-4">
            {!admin && <p role="status" className="mb-3 rounded bg-infobg p-3 text-info">Changing thresholds needs the Administrator role. The backend enforces this. In this demo, sign out and choose Administrator on the sign-in screen.</p>}
            <p className="mb-2 text-mute">Thresholds decide what the AI can do alone. A case with a conflicting field is never auto-matched.</p>
            {LABELS.map(([k, l, mn, mx, h]) => <label key={k} className="grid grid-cols-[minmax(120px,170px)_1fr_52px] items-center gap-3 py-2"><span>{l}<small className="block text-mute">{h}</small></span><input type="range" min={mn} max={mx} value={d[k]} disabled={!admin} onChange={(e) => set(k, +e.target.value)} aria-label={l} /><output>{d[k]}%</output></label>)}
            <table className="mt-3 w-full text-[13px]"><thead><tr><th className="th">Outcome</th><th className="th">Now</th><th className="th">With draft</th><th className="th">Change</th></tr></thead><tbody>{(["MATCH", "REVIEW", "NO_MATCH"] as Outcome[]).map((o) => <tr key={o}><td className="td"><OutcomeChip o={o} /></td><td className="td">{a[o]}</td><td className="td">{b[o]}</td><td className="td">{b[o] - a[o] > 0 ? "+" : ""}{b[o] - a[o]}</td></tr>)}</tbody></table>
            <p className="mt-2 text-xs text-mute">{moved} of {POP.length} recent analyses would change outcome (synthetic sample). Open cases are not changed. New analyses use the saved values.</p>
            {d.match < 85 && <p role="alert" className="mt-2 rounded bg-errbg p-3 text-err">A match threshold below 85% raises the risk of linking two different patients. Ask a clinical lead to approve this change.</p>}
            <div className="mt-4 flex gap-2"><button className="btn" disabled={!admin} onClick={() => setD(DEFAULT_THRESHOLDS)}>Reset to defaults</button><span className="flex-1" /><button className="btn btn-primary" disabled={!admin || !changed} onClick={() => setAsk(true)}>Apply thresholds</button></div></div>}
          {sec === "Session and security" && <div className="space-y-3 p-4"><p className="text-mute">Idle timeout: {s.idleMinutes} min. Multi-factor sign-in: required (demo). Password and code checks are required for unlinking and threshold changes.</p>
            <label className="block text-mute">Idle timeout<select className="field max-w-xs" disabled={!admin} value={s.idleMinutes} onChange={(e) => s.setIdleMinutes(+e.target.value)}>{[1, 5, 15, 30].map((m) => <option key={m} value={m}>{m} min</option>)}</select></label>
            <button className="btn" onClick={() => s.lock("manual lock")}>Lock now</button></div>}
          {sec === "Privacy" && <div className="p-4"><p className="mb-2 text-mute">These protections are always on. Changing them is a backend policy decision.</p>{["Mask patient identifiers by default", "Require a reason before revealing details", "Log every reveal and decision"].map((t) => <label key={t} className="flex items-center gap-2 py-2"><input type="checkbox" checked disabled /> {t}</label>)}</div>}
        </section>
      </div>
      <Modal open={ask} title="Apply new thresholds?" onClose={() => setAsk(false)} footer={<><button className="btn" onClick={() => setAsk(false)}>Cancel</button><button className="btn btn-primary" disabled={!note.trim()} onClick={apply}>Apply thresholds</button></>}>
        <p className="text-mute">Match from {s.thresholds.match}% to {d.match}%, reject below {s.thresholds.reject}% to {d.reject}%, terminology from {s.thresholds.term}% to {d.term}%. This changes how new analyses are decided.</p>
        <label className="block text-mute">Reason (required)<textarea className="field" rows={2} value={note} onChange={(e) => setNote(e.target.value)} /></label></Modal>
    </>
  );
}
