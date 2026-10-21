"use client";
import { useState } from "react";
import Link from "next/link";
import clsx from "clsx";
import { PageHeader } from "@/components/layout/PageHeader";
import { EmptyState, ErrorState } from "@/components/ui/EmptyState";
import { Skeleton } from "@/components/ui/Skeleton";
import { Status } from "@/components/ui/Status";
import { TierChip } from "@/components/healthcare/Case";
import { useMask, useStore } from "@/lib/store";
const TABS = [["review", "Needs review"], ["match", "Auto-matched"], ["nomatch", "Auto-rejected"], ["all", "All"]] as const;
const STAT = ["All", "Open", "Pending", "Escalated", "Confirmed", "Rejected", "Unlinked"];
export default function ReviewPage() {
  const { cases, loading, error, reload, thresholds } = useStore(); const m = useMask();
  const [tab, setTab] = useState<(typeof TABS)[number][0]>("review"), [pri, setPri] = useState("All"), [st, setSt] = useState("All");
  const openN = cases.filter((c) => !c.auto && ["Open", "Pending", "Escalated"].includes(c.status)).length;
  const rows = cases.filter((c) => (tab === "all" || (tab === "review" ? !c.auto : tab === "match" ? c.auto === "MATCH" : c.auto === "NO_MATCH")) && (pri === "All" || c.priority === pri) && (st === "All" || c.status === st));
  return (
    <>
      <PageHeader title="Review Queue" description="Cases that need a human decision before records are linked. Auto-decided cases can be spot-checked." />
      <section className="panel">
        <div role="group" aria-label="Case type" className="flex gap-1 overflow-x-auto border-b border-line px-3 pt-2">{TABS.map(([k, l]) => <button key={k} aria-pressed={tab === k} onClick={() => setTab(k)} className={clsx("whitespace-nowrap border-b-2 px-3 py-2", tab === k ? "border-accent font-semibold" : "border-transparent text-mute")}>{l}{k === "review" ? ` (${openN})` : ""}</button>)}</div>
        <div className="flex flex-wrap gap-4 border-b border-line p-3 text-xs text-mute">
          <label>Priority <select className="ml-1 rounded border border-line bg-surf px-2 py-1 text-sm" value={pri} onChange={(e) => setPri(e.target.value)}>{["All", "High", "Medium", "Low"].map((x) => <option key={x}>{x}</option>)}</select></label>
          <label>Status <select className="ml-1 rounded border border-line bg-surf px-2 py-1 text-sm" value={st} onChange={(e) => setSt(e.target.value)}>{STAT.map((x) => <option key={x}>{x}</option>)}</select></label></div>
        {error ? <ErrorState message={error} onRetry={reload} /> : loading && !cases.length ? <Skeleton rows={5} /> : rows.length === 0 ? <EmptyState title="No identity resolution cases require review." hint="No cases match these filters." action={<button className="btn" onClick={() => { setPri("All"); setSt("All"); }}>Clear filters</button>} /> : (
          <div className="max-h-[70vh] overflow-auto"><table className="w-full text-[13px]"><thead><tr>{["Case", "Patient A", "Patient B", "Hospitals", "Confidence", "Reason", "Age", "Priority", "Reviewer", "Status"].map((h) => <th key={h} scope="col" className="th sticky top-0 bg-surf">{h}</th>)}</tr></thead>
            <tbody>{rows.map((c) => <tr key={c.id} className="hover:bg-canvas"><td className="td"><Link className="font-medium text-lnk hover:underline" href={`/resolution?c=${c.id}`}>{c.id}</Link></td>
              <td className="td">{m.name(c.fields[0].a)}<div className="text-xs text-mute">{c.patientAId}</div></td><td className="td">{m.name(c.fields[0].b)}<div className="text-xs text-mute">{c.patientBId}</div></td><td className="td">A → B</td>
              <td className="td">{c.confidence}%<div className="mt-1">{c.confidence >= thresholds.match ? "High confidence" : <TierChip c={c.confidence} t={thresholds} />}</div></td><td className="td">{c.reason}</td><td className="td">{c.age}</td>
              <td className="td">{c.priority === "High" ? <b>High</b> : c.priority}</td><td className="td">{c.reviewer}</td>
              <td className="td">{["Open", "Confirmed", "Rejected", "Auto-matched", "Auto-rejected"].includes(c.status) ? c.status : <Status tone={c.status === "Escalated" ? "err" : "warn"}>{c.status}</Status>}</td></tr>)}</tbody></table></div>)}
      </section>
      <p className="mt-4 text-xs text-mute">Synthetic data only.</p>
    </>
  );
}
