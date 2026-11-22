"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import clsx from "clsx";
import { PageHeader } from "@/components/layout/PageHeader";
import { Status } from "@/components/ui/Status";
import { Modal } from "@/components/ui/Modal";
import { api, ApiError, isMock } from "@/lib/api";
import { FHIR } from "@/lib/mock2";
import { useMask } from "@/lib/store";
import type { FhirConversionResponse, Patient } from "@/lib/types";
const kv = (o: Record<string, string>) => <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 p-4">{Object.entries(o).map(([k, v]) => <div key={k} className="contents"><dt className="text-mute">{k}</dt><dd className="break-words">{v}</dd></div>)}</dl>;
function DemoTransformationPage() {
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

function LiveTransformationPage() {
  const mask = useMask();
  const [patients, setPatients] = useState<Patient[] | null>(null);
  const [patientId, setPatientId] = useState("");
  const [loading, setLoading] = useState(true);
  const [listError, setListError] = useState<string | null>(null);
  const [confirmationOpen, setConfirmationOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [conversion, setConversion] = useState<FhirConversionResponse | null>(null);
  const [error, setError] = useState<unknown>(null);

  const loadPatients = useCallback(async () => {
    setLoading(true); setListError(null);
    try {
      const rows = await api.listPatients();
      setPatients(rows);
      setPatientId((current) => rows.some((patient) => patient.concordId === current) ? current : rows[0]?.concordId ?? "");
    } catch (e) {
      setListError(e instanceof Error ? e.message : "Unable to load patients.");
    } finally {
      setLoading(false);
    }
  }, []);
  useEffect(() => { void loadPatients(); }, [loadPatients]);

  const submit = async () => {
    if (!patientId || submitting) return;
    setConfirmationOpen(false); setSubmitting(true); setError(null); setConversion(null);
    try { setConversion(await api.convertPatientToFhir(patientId)); }
    catch (e) { setError(e); }
    finally { setSubmitting(false); }
  };
  const errorMessage = error instanceof Error ? error.message : "FHIR conversion failed.";
  const validationDetails = error instanceof ApiError && error.details && typeof error.details === "object" && "errors" in error.details
    ? error.details.errors
    : null;

  return (
    <>
      <PageHeader title="FHIR Transformation" description="Generate, validate, and submit resources using the existing FastAPI conversion endpoint." />
      <section className="panel p-4">
        <p className="text-sm text-mute">This endpoint also creates resources in HAPI FHIR. There is no read-only transformation or validation endpoint.</p>
        {loading ? <p role="status" className="mt-3 text-sm text-mute">Loading patients…</p>
          : listError ? <div className="mt-3"><p role="alert" className="text-sm text-err">{listError}</p><button className="btn mt-2" onClick={() => void loadPatients()}>Retry</button></div>
            : !patients?.length ? <p className="mt-3 text-sm text-mute">No patient records are available.</p>
              : <div className="mt-3 flex flex-wrap items-end gap-3">
                <label className="min-w-[18rem] text-sm text-mute">Concord patient
                  <select className="field mt-1" value={patientId} onChange={(event) => { setPatientId(event.target.value); setConversion(null); setError(null); }}>
                    {patients.map((patient) => <option key={patient.concordId} value={patient.concordId}>{mask.name(patient.name)} · {patient.concordId}</option>)}
                  </select>
                </label>
                <button className="btn btn-primary" type="button" disabled={!patientId || submitting} onClick={() => setConfirmationOpen(true)}>
                  {submitting ? "Submitting to HAPI…" : "Review HAPI submission"}
                </button>
              </div>}
      </section>
      {error !== null && <section className="panel mt-4 p-4">
        <h2 className="font-semibold text-err">Conversion or submission failed</h2>
        <p role="alert" className="mt-2 text-sm">{errorMessage}</p>
        {validationDetails !== null && <pre className="mt-3 max-h-80 overflow-auto rounded bg-canvas p-3 text-xs">{JSON.stringify(validationDetails, null, 2)}</pre>}
        <p className="mt-3 text-xs text-mute">The backend creates the Patient resource before validating the clinical resources. A validation error may therefore occur after a Patient has already been created in HAPI.</p>
      </section>}
      {conversion && <section className="mt-4 space-y-4">
        <div className="panel p-4">
          <Status tone="ok">Conversion returned successfully</Status>
          <p className="mt-2 text-sm">Backend generated {conversion.resource_count} resource(s). HAPI returned responses for {conversion.hapi.resource_count} submission(s); retrieval/persistence was not independently checked.</p>
          <p className="mt-2 text-xs text-mute">The current endpoint validates generated clinical resources before submitting them. It does not validate the Patient resource.</p>
          <p className="mt-1 break-all font-mono text-xs text-mute">HAPI Patient ID: {conversion.hapi_patient_id}</p>
        </div>
        <section className="panel overflow-hidden">
          <h2 className="border-b border-line p-3.5 font-semibold">FHIR resources returned by FastAPI</h2>
          <div className="divide-y divide-line">{conversion.resources.map((resource, index) => (
            <details key={`${resource.resourceType}-${String(resource.id ?? index)}`} className="p-3.5">
              <summary className="cursor-pointer font-medium">{resource.resourceType}{resource.id ? `/${String(resource.id)}` : ""}</summary>
              {mask.revealed ? <pre className="mt-2 max-h-96 overflow-auto rounded bg-canvas p-3 text-xs">{JSON.stringify(resource, null, 2)}</pre> : <p className="mt-2 text-sm text-mute">FHIR payload hidden while patient privacy masking is active. Reveal details with a reason to view it.</p>}
            </details>
          ))}</div>
        </section>
        <section className="panel overflow-hidden">
          <h2 className="border-b border-line p-3.5 font-semibold">HAPI responses returned by FastAPI</h2>
          <div className="divide-y divide-line">{conversion.hapi.resources.map((entry, index) => (
            <details key={`${entry.resourceType}-${entry.hapi_resource_id ?? index}`} className="p-3.5">
              <summary className="cursor-pointer font-medium">{entry.resourceType} · HAPI ID: {entry.hapi_resource_id ?? "Not returned"}</summary>
              {mask.revealed ? <pre className="mt-2 max-h-96 overflow-auto rounded bg-canvas p-3 text-xs">{JSON.stringify(entry.response, null, 2)}</pre> : <p className="mt-2 text-sm text-mute">FHIR payload hidden while patient privacy masking is active. Reveal details with a reason to view it.</p>}
            </details>
          ))}</div>
        </section>
      </section>}
      <Modal open={confirmationOpen} title="Submit FHIR resources to HAPI?" onClose={() => setConfirmationOpen(false)} footer={<><button className="btn" onClick={() => setConfirmationOpen(false)}>Cancel</button><button className="btn btn-danger" disabled={submitting} onClick={() => void submit()}>Submit to HAPI</button></>}>
        <p className="text-sm text-mute">This action creates a Patient and the available clinical resources in HAPI. Repeating it may create duplicates; the backend does not provide an idempotency guarantee.</p>
        <p className="text-sm text-mute">The current endpoint sends the Patient before validating clinical resources. If that later validation fails, the Patient may still have been created.</p>
      </Modal>
    </>
  );
}

export default function TransformationPage() {
  return isMock ? <DemoTransformationPage /> : <LiveTransformationPage />;
}
