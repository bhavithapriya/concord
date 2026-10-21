"use client";
import { useRef, useState } from "react";
import clsx from "clsx";
import { PageHeader } from "@/components/layout/PageHeader";
import { Status } from "@/components/ui/Status";
import { FHIR } from "@/lib/mock2";
const kv = (o: Record<string, string>) => <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 p-4">{Object.entries(o).map(([k, v]) => <div key={k} className="contents"><dt className="text-mute">{k}</dt><dd className="break-words">{v}</dd></div>)}</dl>;
export default function TransformationPage() {
  const [i, setI] = useState(0); const refs = useRef<(HTMLButtonElement | null)[]>([]); const x = FHIR[i];
  const key = (e: React.KeyboardEvent, n: number) => { const d = e.key === "ArrowRight" ? 1 : e.key === "ArrowLeft" ? -1 : 0; if (!d) return; e.preventDefault(); const m = (n + d + FHIR.length) % FHIR.length; setI(m); refs.current[m]?.focus(); };
  return (
    <>
      <PageHeader title="Transformation" description="How hospital source data becomes a FHIR R4 resource. Synthetic example records." />
      <section className="panel mb-4">
        <div role="tablist" aria-label="Resource type" className="flex gap-1 overflow-x-auto border-b border-line px-3 pt-2">{FHIR.map((f, n) => <button key={f.type} ref={(el) => { refs.current[n] = el; }} role="tab" id={`tab-${n}`} aria-selected={n === i} aria-controls="tp" tabIndex={n === i ? 0 : -1} onClick={() => setI(n)} onKeyDown={(e) => key(e, n)} className={clsx("whitespace-nowrap border-b-2 px-3 py-2", n === i ? "border-accent font-semibold" : "border-transparent text-mute")}>{f.type}</button>)}</div>
        <div className="flex items-center gap-3 p-3.5"><Status tone="ok">Valid</Status><span className="text-xs text-mute">Validated against FHIR R4 · Source: Hospital A</span></div>
      </section>
      <div id="tp" role="tabpanel" aria-labelledby={`tab-${i}`} tabIndex={0} className="grid gap-4 lg:grid-cols-3">
        <section className="panel"><div className="flex justify-between border-b border-line p-3.5"><h2 className="font-semibold">Hospital source data</h2><span className="text-xs text-mute">As received</span></div>{kv(x.source)}</section>
        <section className="panel"><div className="flex justify-between border-b border-line p-3.5"><h2 className="font-semibold">Normalized data</h2><span className="text-xs text-mute">Standard formats</span></div>{kv(x.normalized)}</section>
        <section className="panel"><div className="flex justify-between border-b border-line p-3.5"><h2 className="font-semibold">FHIR R4 resource</h2><span className="text-xs text-mute">{x.type}/{String(x.resource.id)}</span></div>{kv({ resourceType: x.type, id: String(x.resource.id), status: String(x.resource.status ?? "n/a") })}
          <details className="border-t border-line"><summary className="cursor-pointer p-3.5 text-lnk">View FHIR JSON</summary><pre tabIndex={0} className="overflow-auto rounded-b-lg bg-canvas p-3.5 font-mono text-xs leading-relaxed">{JSON.stringify(x.resource, null, 2)}</pre></details></section>
      </div>
      <section className="panel mt-4"><div className="border-b border-line p-3.5"><h2 className="font-semibold">Source field to FHIR path</h2></div><table className="w-full text-[13px]"><thead><tr><th className="th">Source field</th><th className="th">FHIR path</th></tr></thead><tbody>{x.paths.map(([a, b]) => <tr key={a}><td className="td">{a}</td><td className="td">{b}</td></tr>)}</tbody></table></section>
      <p className="mt-4 text-xs text-mute">Synthetic example data. Verify codes against the official terminology releases.</p>
    </>
  );
}
