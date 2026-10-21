"use client";
import { useState } from "react";
import { PageHeader } from "@/components/layout/PageHeader";
import { EmptyState } from "@/components/ui/EmptyState";
import { Status } from "@/components/ui/Status";
import { useStore } from "@/lib/store";
const CATS = ["All", "Match approval", "Review decision", "Terminology mapping", "Configuration", "Transformation", "Exchange", "Record change", "Access"];
export default function AuditPage() {
  const { audit } = useStore(); const [cat, setCat] = useState("All");
  const rows = audit.filter((a) => cat === "All" || a.category === cat);
  return (
    <>
      <PageHeader title="Audit & Privacy" description="Who accessed or changed what, and when." />
      <section className="panel">
        <div className="flex flex-wrap items-center gap-3 border-b border-line p-3"><Status tone="ok">Privacy protected</Status><Status tone="ok">FHIR R4</Status><Status tone="ok">Access logged</Status><span className="flex-1" />
          <label className="text-xs text-mute">Category <select className="ml-1 rounded border border-line bg-surf px-2 py-1 text-sm text-ink" value={cat} onChange={(e) => setCat(e.target.value)}>{CATS.map((c) => <option key={c}>{c}</option>)}</select></label></div>
        {rows.length === 0 ? <EmptyState title="No audit events in this category." /> : <div className="max-h-[70vh] overflow-auto"><table className="w-full text-[13px]"><thead><tr>{["Timestamp", "User", "Action", "Resource", "Result", "Category", "Session"].map((h) => <th key={h} scope="col" className="th sticky top-0 bg-surf">{h}</th>)}</tr></thead>
          <tbody>{rows.map((a) => <tr key={a.id} className="hover:bg-canvas"><td className="td">{a.timestamp}</td><td className="td">{a.user}</td><td className="td">{a.action}</td><td className="td">{a.resource}</td><td className="td">{a.result === "Success" ? "Success" : <Status tone={a.result === "Failed" ? "err" : "warn"}>{a.result}</Status>}</td><td className="td">{a.category}</td><td className="td">{a.session}</td></tr>)}</tbody></table></div>}
      </section>
      <p className="mt-4 text-xs text-mute">In production the server writes this log, and it must be tamper-evident. Values are rendered as text, never as HTML.</p>
    </>
  );
}
