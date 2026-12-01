"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import clsx from "clsx";
import { Activity, FileCode2, RefreshCw, Search, Send, ShieldCheck } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { EmptyState, ErrorState } from "@/components/ui/EmptyState";
import { LoadingSkeleton } from "@/components/ui/LoadingSkeleton";
import { Modal } from "@/components/ui/Modal";
import { StatCard } from "@/components/ui/StatCard";
import { Status } from "@/components/ui/Status";
import { api, ApiError, isMock, type DashboardSummary } from "@/lib/api";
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

const SUPPORTED_FHIR_RESOURCES = [
  { key: "Patient", label: "Patient" },
  { key: "Encounter", label: "Encounter" },
  { key: "Condition", label: "Condition" },
  { key: "Medication", label: "MedicationRequest" },
  { key: "Observation", label: "Observation" },
  { key: "Procedure", label: "Procedure" },
  { key: "AllergyIntolerance", label: "AllergyIntolerance" },
] as const;

function LiveTransformationPage() {
  const mask = useMask();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [patients, setPatients] = useState<Patient[] | null>(null);
  const [patientFilter, setPatientFilter] = useState("");
  const [patientId, setPatientId] = useState("");
  const [loading, setLoading] = useState(true);
  const [listError, setListError] = useState<string | null>(null);
  const [confirmationOpen, setConfirmationOpen] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [conversion, setConversion] = useState<FhirConversionResponse | null>(null);
  const [error, setError] = useState<unknown>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setListError(null);
    try {
      const [rows, dash] = await Promise.all([
        api.listPatients(),
        api.getDashboardSummary().catch(() => null),
      ]);
      setPatients(rows);
      if (dash) setSummary(dash);
      setPatientId((current) =>
        rows.some((patient) => patient.concordId === current)
          ? current
          : rows[0]?.concordId ?? ""
      );
    } catch (e) {
      setListError(e instanceof Error ? e.message : "Unable to load patients.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const submit = async () => {
    if (!patientId || submitting) return;
    setConfirmationOpen(false);
    setSubmitting(true);
    setError(null);
    setConversion(null);
    try {
      const res = await api.convertPatientToFhir(patientId);
      setConversion(res);
      const dash = await api.getDashboardSummary().catch(() => null);
      if (dash) setSummary(dash);
    } catch (e) {
      setError(e);
    } finally {
      setSubmitting(false);
    }
  };

  const errorMessage = error instanceof Error ? error.message : "FHIR conversion failed.";
  const validationDetails =
    error instanceof ApiError &&
    error.details &&
    typeof error.details === "object" &&
    "errors" in error.details
      ? error.details.errors
      : null;

  const filteredPatients = (patients ?? []).filter((p) => {
    const q = patientFilter.trim().toLowerCase();
    if (!q) return true;
    return (
      p.concordId.toLowerCase().includes(q) ||
      (mask.revealed && p.name.toLowerCase().includes(q))
    );
  });

  const selectedPatient = (patients ?? []).find((p) => p.concordId === patientId) ?? null;
  const fhirStatus = summary?.fhir.status ?? "unavailable";
  const fhirTone = fhirStatus === "connected" ? "ok" : fhirStatus === "partial" ? "warn" : "err";

  return (
    <div className="space-y-6">
      <PageHeader
        title="FHIR Transformation & Exchange"
        description="Convert PostgreSQL patient records to FHIR R4, validate clinical resources, and submit to HAPI FHIR."
      >
        <Status tone={mask.revealed ? "warn" : "ok"}>
          <ShieldCheck aria-hidden className="h-3.5 w-3.5" />
          {mask.revealed ? "PII Revealed (Logged)" : "PII Masked"}
        </Status>
        <button type="button" className="btn" disabled={loading} onClick={() => void loadData()}>
          <RefreshCw aria-hidden className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
          <span>{loading ? "Refreshing…" : "Refresh"}</span>
        </button>
      </PageHeader>

      <section aria-label="FHIR Overview" className="grid gap-4 sm:grid-cols-3">
        <StatCard
          label="HAPI FHIR R4 Status"
          value={fhirStatus.toUpperCase()}
          description={summary?.fhir.server ?? "HAPI FHIR R4 server"}
          trend={fhirStatus === "connected" ? "Online" : "Check server"}
          trendTone={fhirTone}
          icon={Activity}
        />
        <StatCard
          label="Total HAPI Resources"
          value={summary ? summary.fhir.total_resources : "—"}
          description="Live resource count from HAPI FHIR"
          icon={FileCode2}
        />
        <StatCard
          label="Supported Resource Types"
          value={SUPPORTED_FHIR_RESOURCES.length}
          description="Patient, Encounter, Condition, MedicationRequest, Observation, Procedure, AllergyIntolerance"
          icon={Send}
        />
      </section>

      {summary && (
        <section className="panel p-5">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-ink">Supported FHIR R4 Resources</h2>
            <Status tone={fhirTone}>{fhirStatus}</Status>
          </div>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-7">
            {SUPPORTED_FHIR_RESOURCES.map(({ key, label }) => {
              const count = summary.fhir.resource_counts[key] ?? null;
              return (
                <div key={key} className="rounded-xl border border-line bg-canvas/60 px-3 py-2.5">
                  <div className="truncate text-xs font-medium text-mute">{label}</div>
                  <div className="mt-1 text-lg font-bold text-ink">
                    {count === null ? "—" : count.toLocaleString()}
                  </div>
                </div>
              );
            })}
          </div>
        </section>
      )}

      <section className="panel p-5">
        <div className="border-b border-line pb-3">
          <h2 className="text-sm font-semibold text-ink">Patient-to-FHIR Conversion &amp; HAPI Submission</h2>
          <p className="mt-1 text-xs text-mute">
            Converts the selected Concord patient into FHIR R4 resources, validates clinical resources, and submits them to HAPI FHIR.
          </p>
        </div>

        {loading ? (
          <LoadingSkeleton rows={3} />
        ) : listError ? (
          <ErrorState message={listError} onRetry={() => void loadData()} />
        ) : !patients?.length ? (
          <EmptyState title="No patient records available" hint="Ingest hospital datasets first." />
        ) : (
          <div className="mt-4 grid gap-5 lg:grid-cols-12">
            <div className="space-y-3 lg:col-span-7">
              <div className="flex items-center gap-2 rounded-lg border border-line bg-canvas px-3 py-1.5 focus-within:border-action">
                <Search aria-hidden className="h-4 w-4 shrink-0 text-mute" />
                <input
                  type="search"
                  aria-label="Filter patients"
                  placeholder={mask.revealed ? "Filter by name or Concord ID..." : "Filter by Concord ID..."}
                  value={patientFilter}
                  onChange={(e) => setPatientFilter(e.target.value)}
                  className="min-w-0 flex-1 bg-transparent text-sm text-ink placeholder:text-mute outline-none"
                />
              </div>

              <label className="block text-xs font-semibold text-ink">
                Select Concord Patient ({filteredPatients.length})
                <select
                  className="field mt-1.5"
                  value={patientId}
                  onChange={(event) => {
                    setPatientId(event.target.value);
                    setConversion(null);
                    setError(null);
                  }}
                >
                  {filteredPatients.map((patient) => (
                    <option key={patient.concordId} value={patient.concordId}>
                      {mask.name(patient.name)} · {patient.concordId}
                    </option>
                  ))}
                </select>
              </label>

              <button
                className="btn btn-primary"
                type="button"
                disabled={!patientId || submitting}
                onClick={() => setConfirmationOpen(true)}
              >
                <Send aria-hidden className="h-4 w-4" />
                <span>{submitting ? "Submitting to HAPI…" : "Review & Submit to HAPI"}</span>
              </button>
            </div>

            {selectedPatient && (
              <div className="rounded-xl border border-line bg-canvas/50 p-4 lg:col-span-5">
                <div className="text-xs font-semibold uppercase tracking-wider text-mute">
                  Selected Patient
                </div>
                <dl className="mt-2.5 grid grid-cols-[auto_1fr] gap-x-4 gap-y-1.5 text-xs">
                  <dt className="text-mute">Concord ID</dt>
                  <dd className="break-all font-mono font-semibold text-ink">{selectedPatient.concordId}</dd>
                  <dt className="text-mute">Name</dt>
                  <dd className="font-medium text-ink">{mask.name(selectedPatient.name)}</dd>
                  <dt className="text-mute">DOB</dt>
                  <dd className="text-ink">{mask.dob(selectedPatient.dob)}</dd>
                  <dt className="text-mute">Gender</dt>
                  <dd className="capitalize text-ink">{selectedPatient.gender || "—"}</dd>
                </dl>
              </div>
            )}
          </div>
        )}
      </section>

      {error !== null && (
        <section className="panel border-err/30 p-5" role="alert">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-sm font-semibold text-err">Conversion, Validation, or HAPI Submission Failed</h2>
            <Status tone="err">Failed</Status>
          </div>
          <p className="mt-2 text-sm text-ink">{errorMessage}</p>
          {validationDetails !== null && (
            <pre className="mt-3 max-h-80 overflow-auto rounded-xl border border-line bg-canvas p-3 text-xs">
              {JSON.stringify(validationDetails, null, 2)}
            </pre>
          )}
          <p className="mt-3 text-xs text-mute">
            Note: The backend creates the Patient resource before validating clinical resources. A validation or HAPI error may occur after a Patient resource was sent.
          </p>
        </section>
      )}

      {conversion && (
        <section className="space-y-4">
          <div className="panel p-5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2">
                <Status tone="ok">Converted ({conversion.resource_count})</Status>
                <Status tone="ok">Validated</Status>
                <Status tone="ok">HAPI Submitted ({conversion.hapi.resource_count})</Status>
              </div>
              <span className="font-mono text-xs text-mute">
                HAPI Patient ID: {conversion.hapi_patient_id}
              </span>
            </div>
            <p className="mt-3 text-sm text-ink">
              Backend generated {conversion.resource_count} FHIR R4 resource(s) and HAPI returned {conversion.hapi.resource_count} submission response(s).
            </p>
          </div>

          <section className="panel overflow-hidden">
            <h2 className="border-b border-line px-5 py-3.5 text-sm font-semibold text-ink">
              Generated FHIR R4 Resources
            </h2>
            <div className="divide-y divide-line">
              {conversion.resources.map((resource, index) => (
                <details
                  key={`${resource.resourceType}-${String(resource.id ?? index)}`}
                  className="px-5 py-3.5"
                >
                  <summary className="cursor-pointer text-sm font-medium text-ink">
                    {resource.resourceType}
                    {resource.id ? `/${String(resource.id)}` : ""}
                  </summary>
                  {mask.revealed ? (
                    <pre className="mt-2 max-h-96 overflow-auto rounded-xl bg-canvas p-3 text-xs">
                      {JSON.stringify(resource, null, 2)}
                    </pre>
                  ) : (
                    <p className="mt-2 text-xs text-mute">
                      FHIR payload hidden while patient privacy masking is active. Reveal details with a reason to view it.
                    </p>
                  )}
                </details>
              ))}
            </div>
          </section>

          <section className="panel overflow-hidden">
            <h2 className="border-b border-line px-5 py-3.5 text-sm font-semibold text-ink">
              HAPI FHIR Submission Responses
            </h2>
            <div className="divide-y divide-line">
              {conversion.hapi.resources.map((entry, index) => (
                <details
                  key={`${entry.resourceType}-${entry.hapi_resource_id ?? index}`}
                  className="px-5 py-3.5"
                >
                  <summary className="cursor-pointer text-sm font-medium text-ink">
                    {entry.resourceType} · HAPI ID: {entry.hapi_resource_id ?? "Not returned"}
                  </summary>
                  {mask.revealed ? (
                    <pre className="mt-2 max-h-96 overflow-auto rounded-xl bg-canvas p-3 text-xs">
                      {JSON.stringify(entry.response, null, 2)}
                    </pre>
                  ) : (
                    <p className="mt-2 text-xs text-mute">
                      HAPI response hidden while patient privacy masking is active.
                    </p>
                  )}
                </details>
              ))}
            </div>
          </section>
        </section>
      )}

      <Modal
        open={confirmationOpen}
        title="Submit FHIR resources to HAPI?"
        onClose={() => setConfirmationOpen(false)}
        footer={
          <>
            <button className="btn" onClick={() => setConfirmationOpen(false)}>
              Cancel
            </button>
            <button
              className="btn btn-danger"
              disabled={submitting}
              onClick={() => void submit()}
            >
              Submit to HAPI
            </button>
          </>
        }
      >
        <p className="text-sm text-mute">
          This action creates a Patient and clinical resources in HAPI FHIR. Repeating it may create duplicates.
        </p>
      </Modal>
    </div>
  );
}

export default function TransformationPage() {
  return isMock ? <DemoTransformationPage /> : <LiveTransformationPage />;
}
