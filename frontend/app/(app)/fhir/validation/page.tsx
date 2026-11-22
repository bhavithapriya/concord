"use client";
import { useState } from "react";
import { PageHeader } from "@/components/layout/PageHeader";
import { EmptyState } from "@/components/ui/EmptyState";
import { isMock } from "@/lib/api";
import { Status } from "@/components/ui/Status";
import { VALIDATION } from "@/lib/mock2";
import { useStore } from "@/lib/store";
import Link from "next/link";
function DemoValidationPage() {
  const { addAudit, notify } = useStore(); const [f, setF] = useState("All");
  const rows = VALIDATION.filter((v) => f === "All" || v.severity === f);
  return (
    <>
      <PageHeader title="Validation" description="FHIR R4 validation results for the latest transformation run."><button className="btn" onClick={() => { addAudit("Validation re-run", "Latest transformation run", "Transformation"); notify("Validation re-run requested."); }}>Re-run validation</button></PageHeader>
      <section className="panel">
        <dl className="flex flex-wrap gap-6 border-b border-line p-3.5">{[["177", "Valid", "ok"], ["3", "Warning", "warn"], ["3", "Invalid", "err"]].map(([n, l, t]) => <div key={l}><dd className="text-xl font-semibold">{n}</dd><dt><Status tone={t as "ok" | "warn" | "err"}>{l}</Status></dt></div>)}</dl>
        <div className="border-b border-line p-3 text-xs text-mute"><label>Severity <select className="ml-1 rounded border border-line bg-surf px-2 py-1 text-sm text-ink" value={f} onChange={(e) => setF(e.target.value)}>{["All", "Invalid", "Warning"].map((x) => <option key={x}>{x}</option>)}</select></label></div>
        {rows.length === 0 ? <EmptyState title="FHIR validation completed successfully." hint="No issues for this filter." /> : <div className="overflow-x-auto"><table className="w-full text-[13px]"><thead><tr>{["Resource", "Path", "Issue", "Severity", "Resolution guidance"].map((h) => <th key={h} scope="col" className="th">{h}</th>)}</tr></thead><tbody>{rows.map((v) => <tr key={v.resource}><td className="td">{v.resource}</td><td className="td">{v.path}</td><td className="td">{v.issue}</td><td className="td"><Status tone={v.severity === "Invalid" ? "err" : "warn"}>{v.severity}</Status></td><td className="td"><details><summary className="cursor-pointer text-lnk">Show guidance</summary><p className="mt-1.5 max-w-xs text-mute">{v.fix}</p></details></td></tr>)}</tbody></table></div>}
      </section>
      <p className="mt-4 text-xs text-mute">Synthetic data only.</p>
    </>
  );
}

function LiveValidationPage() {
  return <>
    <PageHeader title="FHIR Validation" description="Validation feedback from the backend's FHIR conversion workflow." />
    <section className="panel p-5">
      <h2 className="font-semibold">No standalone validation endpoint</h2>
      <p className="mt-2 text-sm text-mute">The current FastAPI implementation validates generated clinical resources inside the conversion-and-submit endpoint. It does not expose a read-only validation route, and the Patient resource is not passed through that validator.</p>
      <p className="mt-2 text-sm text-mute">Run an explicitly confirmed conversion from the Transformation page to see the actual validation outcome and any backend validation errors. The operation also submits resources to HAPI.</p>
      <Link className="btn btn-primary mt-4 inline-block" href="/fhir/transformation">Open Transformation</Link>
    </section>
  </>;
}

export default function ValidationPage() {
  return isMock ? <DemoValidationPage /> : <LiveValidationPage />;
}
