"use client";
import { useState } from "react";
import clsx from "clsx";
import { PageHeader } from "@/components/layout/PageHeader";
import { Modal } from "@/components/ui/Modal";
import { Status } from "@/components/ui/Status";
import { useStore } from "@/lib/store";
import { useWork } from "@/lib/work";
import type { Mapping } from "@/lib/mock2";
const STATUS = ["All", "Ready", "Needs review", "Approved", "Corrected", "Rejected"], DOMAIN = ["All", "Condition", "Lab", "Medication"], SYS = ["ICD-10", "LOINC", "SNOMED CT", "RxNorm"];
type Dlg = { kind: "reject" | "correct" | "alt" | "bulk"; id?: string; alt?: number } | null;
export default function TerminologyPage() {
  const { mappings, aiDown, setAiDown, approve, setMapping } = useWork(); const { thresholds } = useStore();
  const [dom, setDom] = useState("All"), [st, setSt] = useState("All"), [sel, setSel] = useState("TM-104"), [dlg, setDlg] = useState<Dlg>(null);
  const [note, setNote] = useState(""), [reason, setReason] = useState("Not the same concept"), [sys, setSys] = useState(SYS[0]), [code, setCode] = useState(""), [disp, setDisp] = useState("");
  const stat = (m: Mapping) => (m.st !== "Suggested" ? m.st : m.conf >= thresholds.term ? "Ready" : "Needs review");
  const rows = mappings.filter((m) => (dom === "All" || m.domain === dom) && (st === "All" || stat(m) === st));
  const cnt = (k: string) => mappings.filter((m) => stat(m) === k).length;
  const ready = rows.filter((m) => m.st === "Suggested" && m.conf >= thresholds.term);
  const t = mappings.find((m) => m.id === sel), f = t ? t.fin ?? t : null;
  const chip = (m: Mapping) => { const s = stat(m); return s === "Needs review" ? <Status tone="warn">{s}</Status> : s === "Ready" ? <Status tone="info">Ready to approve</Status> : <span>{s}</span>; };
  const open = (d: NonNullable<Dlg>) => { setDlg(d); setNote(""); setCode(""); setDisp(""); setReason("Not the same concept"); setSys(SYS[0]); };
  const close = () => setDlg(null);
  const go = () => { if (!dlg) return; const id = dlg.id!; const n = note.trim();
    if (dlg.kind === "reject") setMapping(id, "Rejected", undefined, `${reason}. ${n}`);
    else if (dlg.kind === "alt" && t) { const a = t.alts[dlg.alt!]; setMapping(id, "Corrected", a, n); }
    else if (dlg.kind === "correct") setMapping(id, "Corrected", { sys, code: code.trim(), disp: disp.trim() }, n);
    close(); };
  const needsNote = dlg && dlg.kind !== "bulk";
  const ok = dlg?.kind === "bulk" || (note.trim() && (dlg?.kind !== "correct" || (code.trim() && disp.trim())));
  return (
    <>
      <PageHeader title="Terminology Mapping" description="Turn each hospital's local codes into standard codes. A person approves every mapping." />
      <section className="panel">
        <div className="flex flex-wrap items-center gap-3 border-b border-line p-3.5"><Status tone={aiDown ? "err" : "ok"}>{aiDown ? "AI service unavailable" : "AI service connected"}</Status><span className="text-xs text-mute">MedGemma 1.5 4B via LangGraph · demo values</span><span className="flex-1" /><button className="btn" onClick={() => setAiDown(!aiDown)}>{aiDown ? "Restore AI service (demo)" : "Simulate AI outage (demo)"}</button></div>
        {aiDown && <div role="alert" className="bg-errbg p-3 text-err">AI suggestions are unavailable. Unmapped codes need manual mapping. Existing approved mappings still apply.</div>}
        <dl className="flex flex-wrap gap-6 border-b border-line p-3.5">{["Ready", "Needs review", "Approved", "Corrected", "Rejected"].map((k) => <div key={k}><dd className="text-xl font-semibold">{cnt(k)}</dd><dt className="text-xs text-mute">{k === "Ready" ? "Ready to approve" : k}</dt></div>)}</dl>
        <div className="flex flex-wrap items-center gap-4 border-b border-line p-3 text-xs text-mute"><label>Domain <select className="ml-1 rounded border border-line bg-surf px-2 py-1 text-sm text-ink" value={dom} onChange={(e) => setDom(e.target.value)}>{DOMAIN.map((x) => <option key={x}>{x}</option>)}</select></label><label>Status <select className="ml-1 rounded border border-line bg-surf px-2 py-1 text-sm text-ink" value={st} onChange={(e) => setSt(e.target.value)}>{STATUS.map((x) => <option key={x}>{x}</option>)}</select></label><span className="flex-1" /><button className="btn btn-primary" disabled={aiDown || ready.length === 0} onClick={() => open({ kind: "bulk" })}>Approve all ready ({ready.length})</button></div>
        {rows.length === 0 ? <div className="p-8 text-center"><h3 className="font-semibold">No mappings match these filters.</h3><button className="btn mt-3" onClick={() => { setDom("All"); setSt("All"); }}>Clear filters</button></div> :
          <div className="overflow-x-auto"><table className="w-full text-[13px]"><thead><tr>{["Hospital", "Domain", "Local code", "Suggested mapping", "Confidence", "Status", ""].map((h) => <th key={h} scope="col" className="th">{h}</th>)}</tr></thead>
            <tbody>{rows.map((m) => { const x = m.fin ?? m; return <tr key={m.id} className={clsx(m.id === sel && "bg-infobg")}><td className="td">{m.hospital}</td><td className="td">{m.domain}</td><td className="td">{m.local}<div className="text-xs text-mute">{m.desc}</div></td><td className="td">{aiDown && m.st === "Suggested" ? "Manual mapping required" : <>{x.sys} {x.code}<div className="text-xs text-mute">{x.disp}</div></>}</td><td className="td">{aiDown ? "—" : `${m.conf}%`}</td><td className="td">{chip(m)}</td><td className="td"><button className="btn" onClick={() => setSel(m.id)}>Review</button></td></tr>; })}</tbody></table></div>}
      </section>
      {t && f && <section className="panel mt-4">
        <div className="flex items-center justify-between border-b border-line p-3.5"><h2 className="font-semibold">{t.id}: {t.local}</h2>{chip(t)}</div>
        {t.st !== "Suggested" && <div className="bg-infobg p-3 text-info">Decision recorded: {t.st.toLowerCase()}.</div>}
        <div className="grid gap-4 p-4 lg:grid-cols-2">
          <section className="panel"><div className="flex justify-between border-b border-line p-3.5"><h3 className="font-semibold">Local code</h3><span className="text-xs text-mute">{t.hospital}</span></div><dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 p-4"><dt className="text-mute">Domain</dt><dd>{t.domain}</dd><dt className="text-mute">Code</dt><dd>{t.local}</dd><dt className="text-mute">Description</dt><dd>{t.desc}</dd></dl></section>
          <section className="panel"><div className="flex justify-between border-b border-line p-3.5"><h3 className="font-semibold">{t.fin ? "Final mapping" : "Suggested mapping"}</h3><span className="text-xs text-mute">{f.sys}</span></div><dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 p-4"><dt className="text-mute">Code</dt><dd>{f.code}</dd><dt className="text-mute">Display</dt><dd>{f.disp}</dd><dt className="text-mute">Confidence</dt><dd>{aiDown ? "—" : `${t.conf}%`}</dd></dl><div aria-hidden className="mx-4 mb-4 h-2 rounded bg-line"><i className="block h-full rounded bg-action" style={{ width: `${aiDown ? 0 : t.conf}%` }} /></div></section>
          <section className="panel"><div className="border-b border-line p-3.5"><h3 className="font-semibold">Why this mapping</h3></div><ul className="divide-y divide-line">{t.ev.map((e) => <li key={e} className="px-4 py-3">{e}</li>)}</ul></section>
          <section className="panel"><div className="border-b border-line p-3.5"><h3 className="font-semibold">Alternatives</h3></div><ul className="divide-y divide-line">{t.alts.length ? t.alts.map((a, i) => <li key={a.code} className="flex items-center justify-between gap-3 px-4 py-3"><div>{a.sys} {a.code}<div className="text-xs text-mute">{a.disp}</div></div><button className="btn" onClick={() => open({ kind: "alt", id: t.id, alt: i })}>Use instead</button></li>) : <li className="px-4 py-3">No close alternatives.</li>}</ul></section>
          <section className="panel"><div className="flex justify-between border-b border-line p-3.5"><h3 className="font-semibold">AI-assisted analysis</h3><span className="text-xs text-mute">{t.id}A7</span></div><ul className="divide-y divide-line"><li className="flex justify-between px-4 py-3"><div>Terminology mapping<div className="text-xs text-mute">Matched the local term against {t.sys}</div></div>{aiDown ? <Status tone="err">Failed</Status> : "Completed"}</li><li className="flex justify-between px-4 py-3"><div>Semantic matching<div className="text-xs text-mute">Abbreviations and context were read</div></div>{aiDown ? <Status tone="err">Failed</Status> : "Completed"}</li></ul><p className="border-t border-line p-3.5 text-xs text-mute">Model MedGemma 1.5 4B · LangGraph · prompt map-v0.2 (demo). Evidence for a reviewer, not a decision.</p></section>
          <section className="panel"><div className="border-b border-line p-3.5"><h3 className="font-semibold">Audit trail</h3></div><ul className="divide-y divide-line">{t.log.map((l, i) => <li key={i} className="px-4 py-3">{l.text}<div className="text-xs text-mute">{l.at}</div></li>)}</ul></section>
        </div>
        <div className="m-4 flex flex-wrap items-center gap-2 rounded-lg border border-line p-3"><b className="mr-auto">Decision</b><button className="btn btn-primary" disabled={aiDown || t.st === "Approved"} onClick={() => approve([t.id])}>Approve mapping</button><button className="btn" onClick={() => open({ kind: "correct", id: t.id })}>Correct mapping</button><button className="btn btn-danger" onClick={() => open({ kind: "reject", id: t.id })}>Reject mapping</button></div>
      </section>}
      <p className="mt-4 text-xs text-mute">Synthetic demo data. Verify codes against the official terminology release before use.</p>
      <Modal open={!!dlg} onClose={close} title={dlg?.kind === "bulk" ? "Approve all ready mappings?" : dlg?.kind === "reject" ? "Reject mapping?" : dlg?.kind === "alt" ? "Use a different code?" : "Correct mapping"}
        footer={<><button className="btn" onClick={close}>Cancel</button><button className="btn btn-primary" disabled={!ok} onClick={() => { if (dlg?.kind === "bulk") { approve(ready.map((m) => m.id)); close(); } else go(); }}>{dlg?.kind === "bulk" ? `Approve ${ready.length}` : "Confirm"}</button></>}>
        {dlg?.kind === "bulk" && <p className="text-mute">{ready.length} mappings with confidence of {thresholds.term}% or higher will be approved. Mappings below {thresholds.term}% are not included. Each approval is logged.</p>}
        {dlg?.kind === "reject" && <><p className="text-mute">The local code stays unmapped and records using it are held back from FHIR transformation.</p><label className="block text-mute">Reason<select className="field" value={reason} onChange={(e) => setReason(e.target.value)}>{["Not the same concept", "Local code too vague", "Needs clinical advice", "Other"].map((x) => <option key={x}>{x}</option>)}</select></label></>}
        {dlg?.kind === "alt" && t && <p className="text-mute">Use {t.alts[dlg.alt!].sys} {t.alts[dlg.alt!].code} ({t.alts[dlg.alt!].disp}) instead of the suggestion.</p>}
        {dlg?.kind === "correct" && <><p className="text-mute">Enter the standard code that should be used.</p><label className="block text-mute">System<select className="field" value={sys} onChange={(e) => setSys(e.target.value)}>{SYS.map((x) => <option key={x}>{x}</option>)}</select></label><label className="block text-mute">Code<input className="field" value={code} onChange={(e) => setCode(e.target.value)} /></label><label className="block text-mute">Display name<input className="field" value={disp} onChange={(e) => setDisp(e.target.value)} /></label></>}
        {needsNote && <label className="block text-mute">Note (required)<textarea className="field" rows={2} value={note} onChange={(e) => setNote(e.target.value)} /></label>}
      </Modal>
    </>
  );
}
