"use client";
import { useState } from "react";
import { PageHeader } from "@/components/layout/PageHeader";
import { EmptyState } from "@/components/ui/EmptyState";
import { Modal } from "@/components/ui/Modal";
import { Status } from "@/components/ui/Status";
import { isMock } from "@/lib/api";
import { saveCsv } from "@/lib/download";
import { useStore } from "@/lib/store";
import { useWork } from "@/lib/work";
import Link from "next/link";
const ST = ["All", "Queued", "Processing", "Successful", "Failed", "Retrying"];
const plain = ["Successful", "Valid"];
function DemoExchangePage() {
  const { exchanges, retryExchange } = useWork(); const { stepUp, addAudit } = useStore();
  const [f, setF] = useState("All"), [ask, setAsk] = useState<string | null>(null);
  const rows = exchanges.filter((e) => f === "All" || e.request === f);
  const req = (s: string) => plain.includes(s) ? s : <Status tone={s === "Failed" ? "err" : s === "Retrying" ? "warn" : "info"} spin={s === "Processing"}>{s}</Status>;
  const val = (s: string) => plain.includes(s) ? s : <Status tone={s === "Invalid" ? "err" : "warn"}>{s}</Status>;
  const exportIt = () => stepUp("export this table", () => { addAudit("Table exported", "exchanges", "Access"); saveCsv("concord-exchanges.csv", ["Exchange ID", "Source", "Destination", "Resources", "Request", "Response", "Validation", "Timestamp"], rows.map((e) => [e.id, e.source, e.dest, e.resources, e.request, e.response, e.validation, e.at])); }, true);
  return (
    <>
      <PageHeader title="API Exchange" description="FHIR resources exchanged between hospitals."><button className="btn" onClick={exportIt}>Export CSV</button></PageHeader>
      <section className="panel">
        <div className="border-b border-line p-3 text-xs text-mute"><label>Request status <select className="ml-1 rounded border border-line bg-surf px-2 py-1 text-sm text-ink" value={f} onChange={(e) => setF(e.target.value)}>{ST.map((x) => <option key={x}>{x}</option>)}</select></label></div>
        {rows.length === 0 ? <EmptyState title="No exchanges with this status." action={<button className="btn" onClick={() => setF("All")}>Show all exchanges</button>} /> : <div className="overflow-x-auto"><table className="w-full text-[13px]"><thead><tr>{["Exchange ID", "Source", "Destination", "FHIR resources", "Request", "Response", "Validation", "Timestamp", ""].map((h) => <th key={h} scope="col" className="th">{h}</th>)}</tr></thead>
          <tbody>{rows.map((e) => <tr key={e.id} className="hover:bg-canvas"><td className="td">{e.id}</td><td className="td">{e.source}</td><td className="td">{e.dest}</td><td className="td">{e.resources}</td><td className="td">{req(e.request)}</td><td className="td">{e.response}</td><td className="td">{val(e.validation)}</td><td className="td whitespace-nowrap">{e.at}</td><td className="td">{e.request === "Failed" && <button className="btn" onClick={() => setAsk(e.id)}>Retry</button>}</td></tr>)}</tbody></table></div>}
      </section>
      <p className="mt-4 text-xs text-mute">Synthetic data only.</p>
      <Modal open={!!ask} title="Retry exchange?" onClose={() => setAsk(null)} footer={<><button className="btn" onClick={() => setAsk(null)}>Cancel</button><button className="btn btn-primary" onClick={() => { const id = ask!; setAsk(null); stepUp("retry this exchange", () => retryExchange(id), false); }}>Retry exchange</button></>}><p className="text-mute">{ask} will be sent again to the destination hospital. Only retry after the validation issues are resolved.</p></Modal>
    </>
  );
}

function LiveExchangePage() {
  return <>
    <PageHeader title="FHIR Exchange" description="HAPI submission responses from the existing Concord conversion workflow." />
    <section className="panel p-5">
      <h2 className="font-semibold">No exchange-history endpoint</h2>
      <p className="mt-2 text-sm text-mute">The backend can submit FHIR resources to HAPI during conversion, but it does not expose an exchange-history or resource-retrieval endpoint. This page does not display demo exchanges in live mode.</p>
      <p className="mt-2 text-sm text-mute">To intentionally submit resources and view the immediate HAPI responses, use the Transformation page. Successful submission responses do not independently verify later retrieval or persistence.</p>
      <Link className="btn btn-primary mt-4 inline-block" href="/fhir/transformation">Open Transformation</Link>
    </section>
  </>;
}

export default function ExchangePage() {
  return isMock ? <DemoExchangePage /> : <LiveExchangePage />;
}
