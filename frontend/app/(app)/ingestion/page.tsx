"use client";
import { useEffect, useMemo, useRef, useState } from "react";
import clsx from "clsx";
import { PageHeader } from "@/components/layout/PageHeader";
import { EmptyState } from "@/components/ui/EmptyState";
import { Modal } from "@/components/ui/Modal";
import { Status } from "@/components/ui/Status";
import Link from "next/link";
import { api, isMock } from "@/lib/api";
import { saveBlob, saveCsv } from "@/lib/download";
import { FIELDS, OUT_HEAD, fhirBundle, guessMap, mapped, maskCell, outRows, parseFile, profile, runDataset, sampleRows, type Dataset, type FieldKey, type Row } from "@/lib/ingest";
import { useStore } from "@/lib/store";
import { useWork } from "@/lib/work";
const STEPS = ["Preview", "Profile", "Map fields", "Validate", "Process"] as const;
const kb = (n: number) => (n ? `${Math.max(1, Math.round(n / 1024))} KB` : "—");
let seq = 0;

export default function IngestionPage() {
  const { addDataset, patchDataset, removeDataset, datasets } = useWork();
  const { revealed, stepUp, addAudit, notify } = useStore();
  const [hospital, setHospital] = useState("Hospital A"), [err, setErr] = useState(""), [processError, setProcessError] = useState(""), [reading, setReading] = useState(false), [over, setOver] = useState(false);
  const [sel, setSel] = useState<string | null>(null), [step, setStep] = useState(0), [busy, setBusy] = useState(false), [pr, setPr] = useState(0), [ask, setAsk] = useState<string | null>(null);
  const timer = useRef<ReturnType<typeof setInterval>>();
  const uploads = useRef<Map<string, File>>(new Map());
  useEffect(() => () => clearInterval(timer.current), []);
  const d = datasets.find((x) => x.id === sel) ?? null;
  useEffect(() => { if (sel && !datasets.some((x) => x.id === sel)) setSel(null); }, [datasets, sel]);
  useEffect(() => {
    const activeIds = new Set(datasets.map((dataset) => dataset.id));
    for (const id of uploads.current.keys()) {
      if (!activeIds.has(id)) uploads.current.delete(id);
    }
  }, [datasets]);

  const make = (name: string, rows: Row[], format: Dataset["format"], size: number): Dataset => {
    const cols = [...new Set(rows.slice(0, 200).flatMap((r) => Object.keys(r)))];
    return { id: `ds${++seq}`, name, format, size, hospital, rows, cols, map: guessMap(cols), addedAt: new Date().toTimeString().slice(0, 5), status: "Uploaded" };
  };
  const pick = async (f?: File) => {
    if (!f) return; setErr(""); setReading(true);
    try { const { rows, format } = await parseFile(f); if (!rows.length) throw new Error("The file has no data rows."); const ds = make(f.name, rows, format, f.size); uploads.current.set(ds.id, f); addDataset(ds); setSel(ds.id); setStep(0); setProcessError(""); }
    catch (e) { setErr(e instanceof Error ? e.message : "Could not read this file."); } finally { setReading(false); }
  };
  const sample = () => { setErr(""); const ds = make("sample_hospital_a_adt.csv", sampleRows(), "CSV", 0); addDataset(ds); setSel(ds.id); setStep(0); setProcessError(""); };
  const open = (x: Dataset) => { setSel(x.id); setStep(x.status === "Processed" ? 4 : 0); setProcessError(""); };
  const start = async () => {
    if (!d) return;
    const file = uploads.current.get(d.id);
    if (!file) { setProcessError("Sample data is a browser-only preview. Upload a Hospital A CSV or Hospital B JSON file to persist records."); return; }
    setProcessError(""); setBusy(true); setPr(0); clearInterval(timer.current);
    let progress = 0;
    timer.current = setInterval(() => { progress = Math.min(progress + 10, 90); setPr(progress); }, 500);
    try {
      const backendResult = await api.ingestDataset(file, d.hospital);
      clearInterval(timer.current); setPr(100);
      patchDataset(d.id, { status: "Processed", backendResult, result: runDataset(d) });
      addAudit("Dataset ingested", `${d.hospital}: ${backendResult.processed_records} accepted, ${backendResult.rejected_records} rejected`, "Transformation");
    } catch (e) {
      setProcessError(e instanceof Error ? e.message : "Backend ingestion failed.");
    } finally {
      clearInterval(timer.current); setBusy(false);
    }
  };
  const remap = (k: FieldKey, v: string) => d && patchDataset(d.id, { map: { ...d.map, [k]: v }, status: "Uploaded", result: undefined, backendResult: undefined });
  const prof = useMemo(() => (d ? d.profile ?? profile(d) : null), [d]);
  const dl = (kind: "csv" | "xlsx" | "json" | "fhir" | "issues") => {
    if (!d?.result) return; const r = d.result, base = d.name.replace(/\.[^.]+$/, "");
    stepUp("download patient data", async () => {
      addAudit("Dataset exported", `${d.hospital} (${kind})`, "Access");
      if (kind === "csv") saveCsv(`${base}_normalized.csv`, OUT_HEAD, outRows(r));
      else if (kind === "json") saveBlob(`${base}_normalized.json`, JSON.stringify(r.ok, null, 2), "application/json");
      else if (kind === "fhir") saveBlob(`${base}_fhir_patients.json`, JSON.stringify(fhirBundle(r), null, 2), "application/fhir+json");
      else if (kind === "issues") saveCsv(`${base}_issues.csv`, ["record", "issue"], r.bad.map((b) => [b.rec, b.msg]));
      else { try { const { default: wx } = await import("write-excel-file"); const cell = (v: string) => ({ value: v, type: String }); const blob = await wx([OUT_HEAD.map(cell), ...outRows(r).map((x) => x.map(cell))], { sheet: "Normalized" }); saveBlob(`${base}_normalized.xlsx`, blob, "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"); } catch { notify("Excel export failed. Use CSV or JSON instead."); } }
    }, true);
  };
  const body = () => {
    if (!d) return null;
    if (step === 0) { const C = d.cols.slice(0, 8); return <><div className="bg-infobg p-3 text-info">Showing 5 of {d.rows.length.toLocaleString()} records{d.cols.length > 8 ? ` · ${d.cols.length - 8} more columns not shown` : ""}</div><div className="overflow-x-auto"><table className="w-full text-[13px]"><thead><tr>{C.map((c) => <th key={c} scope="col" className="th">{c}</th>)}</tr></thead><tbody>{d.rows.slice(0, 5).map((r, i) => <tr key={i}>{C.map((c) => <td key={c} className="td">{maskCell(c, r[c] ?? "", revealed)}</td>)}</tr>)}</tbody></table></div></>; }
    if (step === 1 && prof) { const pii = prof.cols.filter((x) => x.pii).map((x) => x.col); return <>
      <dl className="grid grid-cols-2 border-b border-line sm:grid-cols-4">{[[prof.n.toLocaleString(), "records"], [String(d.cols.length), "columns"], [String(prof.dup), "duplicate rows"], [String(prof.cols.filter((x) => x.pct > 20).length), "columns over 20% missing"]].map(([v, l]) => <div key={l} className="p-3"><dd className="text-xl font-semibold">{v}</dd><dt className="text-xs text-mute">{l}</dt></div>)}</dl>
      {pii.length > 0 && <div role="status" className="bg-infobg p-3 text-info">Likely personal identifiers: {pii.join(", ")}. Handle this dataset as sensitive.</div>}
      <div className="max-h-[50vh] overflow-auto"><table className="w-full text-[13px]"><thead><tr>{["Column", "Type", "Missing", "Distinct", "Range or top values", "Issues"].map((h) => <th key={h} scope="col" className="th sticky top-0 bg-surf">{h}</th>)}</tr></thead>
        <tbody>{prof.cols.map((x) => <tr key={x.col}><td className="td">{x.col}</td><td className="td">{x.type}</td><td className="td">{x.missing} ({x.pct}%)<div aria-hidden className="mt-1 h-1.5 w-16 rounded bg-line"><i className="block h-full rounded bg-warn" style={{ width: `${x.pct}%` }} /></div></td><td className="td">{x.distinct}</td>
          <td className="td">{x.pii && !revealed ? "Hidden while masked" : x.min !== null && ["date", "number"].includes(x.type) ? `${x.min} to ${x.max}` : x.top.map((t) => `${t[0]} (${t[1]})`).join(", ").slice(0, 90)}</td>
          <td className="td">{x.issues.length ? x.issues.map((i) => <div key={i} className="mb-1"><Status tone="warn">{i}</Status></div>) : "None found"}</td></tr>)}</tbody></table></div>
      {prof.more > 0 && <p className="p-3 text-xs text-mute">{prof.more} more columns not profiled.</p>}
      <div className="flex items-center gap-3 border-t border-line p-3"><button className="btn" onClick={() => saveCsv(`${d.name.replace(/\.[^.]+$/, "")}_profile.csv`, ["column", "type", "missing", "missing_pct", "distinct", "issues"], prof.cols.map((x) => [x.col, x.type, x.missing, x.pct, x.distinct, x.issues.join("; ")]))}>Download profile (CSV)</button><span className="text-xs text-mute">Missing values include empty, N/A, null, none and similar.</span></div></>; }
    if (step === 2) return <><div className="bg-infobg p-3 text-info">Map columns for browser-side validation and exports. Server ingestion uses the existing Hospital A CSV or Hospital B JSON field format.</div><table className="w-full text-[13px]"><thead><tr><th className="th">CONCORD field</th><th className="th">Source column</th><th className="th">Example</th></tr></thead><tbody>{FIELDS.map((f) => <tr key={f.key}><td className="td">{f.label}{f.required ? " (required)" : ""}</td><td className="td"><select className="rounded border border-line bg-surf px-2 py-1" aria-label={`Source column for ${f.label}`} value={d.map[f.key]} onChange={(e) => remap(f.key, e.target.value)}><option value="">Not mapped</option>{d.cols.map((c) => <option key={c}>{c}</option>)}</select></td><td className="td">{d.map[f.key] ? maskCell(d.map[f.key], d.rows[0]?.[d.map[f.key]] ?? "", revealed) : ""}</td></tr>)}</tbody></table></>;
    if (step === 3) { if (!mapped(d)) return <div role="alert" className="bg-errbg p-3 text-err">Map Source ID, Name and Date of birth in the previous step first.</div>; const R = runDataset(d);
      return <><dl className="flex flex-wrap gap-6 border-b border-line p-3.5">{[[R.ok.length - R.warn.length, "Valid", "ok"], [R.warn.length, "Warning", "warn"], [R.bad.length, "Invalid", "err"]].map(([n, l, t]) => <div key={String(l)}><dd className="text-xl font-semibold">{n}</dd><dt><Status tone={t as "ok" | "warn" | "err"}>{l}</Status></dt></div>)}</dl>
        <ul className="divide-y divide-line">{R.bad.slice(0, 8).map((x) => <li key={x.rec} className="flex gap-3 px-4 py-3"><Status tone="err">Invalid</Status><div>Record {x.rec}: {x.msg}<div className="text-xs text-mute">Excluded from the output. Listed in the issues report.</div></div></li>)}{R.warn.slice(0, 4).map((x) => <li key={`w${x.rec}`} className="flex gap-3 px-4 py-3"><Status tone="warn">Warning</Status><div>Record {x.rec}: {x.msg}<div className="text-xs text-mute">Kept in the output.</div></div></li>)}{R.bad.length + R.warn.length === 0 && <li className="px-4 py-3">No issues found.</li>}</ul>{R.bad.length > 8 && <p className="p-3 text-xs text-mute">{R.bad.length - 8} more invalid records not shown.</p>}</>; }
    if (d.status === "Processed" && d.backendResult) {
      const response = d.backendResult, r = d.result;
      return <><div role="status" className="p-6 text-center"><Status tone={response.rejected_records ? "warn" : "ok"}>Backend ingestion complete</Status><h3 className="mt-3 text-base font-semibold">Database processing results</h3><p className="text-mute">{response.processed_records} accepted · {response.rejected_records} rejected · {response.total_records_received} patient records from {response.source_rows_received} source rows.</p></div>
        <div className="border-t border-line p-3"><h3 className="mb-2 font-semibold">Generated source mappings</h3><div className="overflow-x-auto"><table className="w-full text-[13px]"><thead><tr>{["Source patient ID", "Concord patient ID", "Source record ID"].map((x) => <th key={x} className="th">{x}</th>)}</tr></thead><tbody>{response.records.slice(0, 20).map((x) => <tr key={x.source_record_id}><td className="td">{x.source_patient_id}</td><td className="td">{x.concord_patient_id}</td><td className="td break-all">{x.source_record_id}</td></tr>)}</tbody></table></div>{response.records.length > 20 && <p className="mt-2 text-xs text-mute">{response.records.length - 20} more mappings are available in the API response.</p>}</div>
        {(response.errors.length > 0 || response.validation_warnings.length > 0) && <div className="border-t border-line p-3"><h3 className="mb-2 font-semibold">Validation issues</h3><ul className="space-y-2">{[...response.errors, ...response.validation_warnings].slice(0, 20).map((issue, i) => <li key={`${issue.record_number}-${issue.field}-${i}`} className="text-sm"><Status tone={i < response.errors.length ? "err" : "warn"}>{i < response.errors.length ? "Error" : "Warning"}</Status> Record {issue.record_number} · {issue.field}: {issue.message}</li>)}</ul></div>}
        <p className="border-t border-line p-3 text-xs text-mute">Downloads below are browser-side preview/export data; only the backend results above confirm database ingestion.</p>
        <div className="flex flex-wrap items-center gap-2 border-t border-line p-3.5">
          <Link href="/patients" className="btn btn-primary">View patients</Link>
          <Link href="/resolution" className="btn">Run identity resolution</Link>
        </div>
        {r && <div className="flex flex-wrap items-center gap-2 border-t border-line p-3.5"><b className="mr-2">Preview exports</b><button className="btn btn-primary" onClick={() => dl("csv")}>CSV</button><button className="btn" onClick={() => dl("xlsx")}>Excel</button><button className="btn" onClick={() => dl("json")}>JSON</button><button className="btn" onClick={() => dl("fhir")}>FHIR Patient bundle</button>{r.bad.length > 0 && <button className="btn" onClick={() => dl("issues")}>Issues report (CSV)</button>}</div>}</>;
    }
    if (busy) return <div role="status" className="p-8 text-center"><h3 className="text-base font-semibold">Uploading {d.name} to the backend</h3><div role="progressbar" aria-label="Backend ingestion progress" aria-valuenow={pr} aria-valuemin={0} aria-valuemax={100} className="mx-auto my-3 h-2 max-w-sm rounded bg-line"><i className="block h-full rounded bg-action transition-[width]" style={{ width: `${pr}%` }} /></div><p>{pr}%</p></div>;
    return <div className="p-8 text-center">{processError && <p role="alert" className="mb-3 bg-errbg p-3 text-err">{processError}</p>}{mapped(d) ? <><h3 className="text-base font-semibold">Ready to upload.</h3><p className="mb-3 text-mute">The original file will be sent to FastAPI for validation, normalization and database persistence.</p><button className="btn btn-primary" onClick={start}>Upload and ingest</button></> : <div role="alert" className="bg-errbg p-3 text-err">Map Source ID, Name and Date of birth before processing.</div>}</div>;
  };
  return (
    <>
      <PageHeader title="Data Ingestion" description="Preview CSV, Excel (.xlsx) and JSON files. Persisted ingestion currently supports Hospital A CSV and Hospital B JSON." />
      <section className="panel mb-4">
        <div className="flex items-center justify-between border-b border-line p-3.5"><h2 className="font-semibold">Add a dataset</h2><label className="flex items-center gap-2 text-xs text-mute">Hospital source<select className="rounded border border-line bg-surf px-2 py-1 text-sm text-ink" value={hospital} onChange={(e) => setHospital(e.target.value)}>{["Hospital A", "Hospital B", "Hospital C"].map((h) => <option key={h}>{h}</option>)}</select></label></div>
        {err && <div role="alert" className="bg-errbg p-3 text-err">{err}</div>}
        {reading ? <div role="status" className="p-8 text-center text-mute">Reading file…</div> :
          <label onDragOver={(e) => { e.preventDefault(); setOver(true); }} onDragLeave={() => setOver(false)} onDrop={(e) => { e.preventDefault(); setOver(false); void pick(e.dataTransfer.files[0]); }} className={clsx("m-4 block cursor-pointer rounded-lg border-2 border-dashed p-7 text-center text-mute focus-within:border-action hover:border-action", over ? "border-action bg-infobg" : "border-line")}>
            <input type="file" accept=".csv,.xlsx,.json" className="sr-only" onChange={(e) => { void pick(e.target.files?.[0]); e.target.value = ""; }} /><b className="text-ink">Choose a file or drop it here</b><br />CSV, Excel (.xlsx) or JSON · up to 5 MB</label>}
        <p className="p-4 pt-0 text-xs text-mute">
          {isMock
            ? "Demo mode: files are read in your browser only and are not sent to a server. "
            : "Files are previewed, profiled, and validated locally first; clicking Upload and ingest in Step 5 sends the original file to FastAPI for PostgreSQL persistence (Hospital A CSV or Hospital B JSON). "}
          <button className="btn ml-2" onClick={sample}>Use sample data</button>
        </p>
      </section>
      <section className="panel mb-4"><div className="flex justify-between border-b border-line p-3.5"><h2 className="font-semibold">Datasets</h2><span className="text-xs text-mute">{datasets.length} in this session</span></div>
        {datasets.length === 0 ? <EmptyState title="No datasets yet." hint="Upload a file or use sample data to begin." /> : <div className="overflow-x-auto"><table className="w-full text-[13px]"><thead><tr>{["Name", "Hospital", "Format", "Size", "Records", "Added", "Status", ""].map((h) => <th key={h} scope="col" className="th">{h}</th>)}</tr></thead>
          <tbody>{datasets.map((x) => <tr key={x.id} className={clsx(x.id === sel && "bg-infobg")}><td className="td">{x.name}</td><td className="td">{x.hospital}</td><td className="td">{x.format}</td><td className="td">{kb(x.size)}</td><td className="td">{x.rows.length.toLocaleString()}</td><td className="td">{x.addedAt}</td><td className="td">{x.status}</td><td className="td whitespace-nowrap"><button className="btn mr-2" onClick={() => open(x)}>Open</button><button className="btn btn-danger" onClick={() => setAsk(x.id)}>Remove</button></td></tr>)}</tbody></table></div>}</section>
      {d && <section className="panel"><div className="flex justify-between border-b border-line p-3.5"><h2 className="font-semibold">{d.name}</h2><span className="text-xs text-mute">{d.format} · {d.hospital}</span></div>
        <ol aria-label="Ingestion steps" className="flex gap-5 overflow-x-auto border-b border-line px-4 py-3">{STEPS.map((t, i) => <li key={t} aria-current={i === step ? "step" : undefined} className={clsx("flex items-center gap-1.5 whitespace-nowrap", i === step ? "font-semibold" : "text-mute")}><span aria-hidden className={clsx("grid h-[22px] w-[22px] place-items-center rounded-full border border-line text-xs", i === step && "border-action bg-action text-white")}>{i < step ? "✓" : i + 1}</span>{t}{i < step && <span className="sr-only"> (done)</span>}</li>)}</ol>
        {body()}
        <div className="flex items-center justify-between border-t border-line p-3 text-xs text-mute"><span>{d.status}</span><span className="space-x-2"><button className="btn" disabled={step === 0 || busy} onClick={() => setStep(step - 1)}>Back</button><button className="btn btn-primary" disabled={step === 4 || busy || (step === 2 && !mapped(d))} onClick={() => setStep(step + 1)}>Next</button></span></div></section>}
      <Modal open={!!ask} title="Remove dataset?" onClose={() => setAsk(null)} footer={<><button className="btn" onClick={() => setAsk(null)}>Cancel</button><button className="btn btn-primary" onClick={() => { const id = ask!; setAsk(null); stepUp("remove this dataset", () => removeDataset(id), true); }}>Remove dataset</button></>}>
        <p className="text-mute">{datasets.find((x) => x.id === ask)?.name} and its normalized output will be removed from this session. In the connected product this deletes the dataset on the server and is recorded in the audit log.</p></Modal>
    </>
  );
}
