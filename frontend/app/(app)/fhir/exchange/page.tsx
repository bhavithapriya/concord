"use client";
import { useCallback, useEffect, useState } from "react";
import { Activity, ArrowRight, ExternalLink, FileCode2, RefreshCw, Server } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { EmptyState, ErrorState } from "@/components/ui/EmptyState";
import { LoadingSkeleton } from "@/components/ui/LoadingSkeleton";
import { Modal } from "@/components/ui/Modal";
import { StatCard } from "@/components/ui/StatCard";
import { Status } from "@/components/ui/Status";
import { api, isMock, type DashboardSummary, type SystemHealth } from "@/lib/api";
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

const ENDPOINT_GROUPS = [
  {
    group: "Authentication & RBAC",
    endpoints: [
      { method: "POST", path: "/api/v1/auth/login", desc: "Authenticate user and issue JWT" },
      { method: "GET", path: "/api/v1/auth/me", desc: "Retrieve current authenticated user & role" },
    ],
  },
  {
    group: "Data Ingestion & Patients",
    endpoints: [
      { method: "POST", path: "/api/v1/ingestion/", desc: "Ingest Hospital A CSV or Hospital B JSON" },
      { method: "GET", path: "/api/v1/patients/", desc: "List unified Concord patients" },
      { method: "GET", path: "/api/v1/patients/{id}", desc: "Retrieve masked/unmasked patient details" },
    ],
  },
  {
    group: "Identity Resolution & Review",
    endpoints: [
      { method: "POST", path: "/api/v1/matching/run", desc: "Run LangGraph cross-hospital identity matching" },
      { method: "GET", path: "/api/v1/reviews/pending", desc: "List pending human-review cases" },
      { method: "POST", path: "/api/v1/reviews/{id}/decision", desc: "Submit MATCH or NO_MATCH decision" },
    ],
  },
  {
    group: "FHIR R4 & HAPI Exchange",
    endpoints: [
      { method: "POST", path: "/api/v1/fhir/convert-patient/{id}", desc: "Convert, validate, and submit to HAPI FHIR" },
      { method: "GET", path: "/api/v1/hospitals/", desc: "List connected hospital nodes" },
      { method: "GET", path: "/api/v1/health/system", desc: "Live backend, PostgreSQL, and HAPI health" },
    ],
  },
] as const;

function LiveExchangePage() {
  const { user } = useStore();
  const canViewHealth =
    !!user?.role && ["Administrator", "Interoperability Operator", "Auditor"].includes(user.role);

  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [health, setHealth] = useState<SystemHealth | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [dash, sys] = await Promise.all([
        api.getDashboardSummary(),
        canViewHealth ? api.getSystemHealth().catch(() => null) : Promise.resolve(null),
      ]);
      setSummary(dash);
      setHealth(sys);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Unable to load API exchange status.");
    } finally {
      setLoading(false);
    }
  }, [canViewHealth]);

  useEffect(() => {
    void load();
  }, [load]);

  const fhirStatus = summary?.fhir.status ?? "unavailable";
  const fhirTone = fhirStatus === "connected" ? "ok" : fhirStatus === "partial" ? "warn" : "err";
  const apiBase = process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/+$/, "") || "http://127.0.0.1:8000";

  return (
    <div className="space-y-6">
      <PageHeader
        title="FHIR & API Exchange"
        description="Live FastAPI service connectivity, HAPI FHIR R4 exchange status, and available API endpoints."
      >
        <a
          href={`${apiBase}/docs`}
          target="_blank"
          rel="noreferrer"
          className="btn"
        >
          <span>Swagger / OpenAPI</span>
          <ExternalLink aria-hidden className="h-3.5 w-3.5" />
        </a>
        <button type="button" className="btn" disabled={loading} onClick={() => void load()}>
          <RefreshCw aria-hidden className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
          <span>{loading ? "Refreshing…" : "Refresh"}</span>
        </button>
      </PageHeader>

      {error && (
        <section className="panel">
          <ErrorState message={error} onRetry={() => void load()} />
        </section>
      )}

      {loading && !summary ? (
        <section className="panel p-4">
          <LoadingSkeleton rows={4} />
        </section>
      ) : (
        <>
          {/* 1. API Connectivity & Service Status */}
          <section aria-label="API connectivity" className="grid gap-4 sm:grid-cols-3">
            <StatCard
              label="HAPI FHIR R4"
              value={fhirStatus.toUpperCase()}
              description={summary?.fhir.server ?? "HAPI FHIR R4 server"}
              trend={fhirStatus === "connected" ? "Connected" : "Check HAPI"}
              trendTone={fhirTone}
              icon={Activity}
            />
            <StatCard
              label="HAPI Resources"
              value={summary ? summary.fhir.total_resources : "—"}
              description="Live resources in HAPI FHIR R4"
              icon={FileCode2}
            />
            <StatCard
              label="System Health"
              value={
                canViewHealth
                  ? (health?.overall_status ?? "unavailable").toUpperCase()
                  : "RBAC Restricted"
              }
              description={
                canViewHealth
                  ? `FastAPI: ${health?.services.backend ?? "—"} · DB: ${health?.services.database ?? "—"}`
                  : "Detailed health restricted to Ops/Admin/Auditor"
              }
              icon={Server}
            />
          </section>

          {/* 2. Execute FHIR Exchange */}
          <section className="panel flex flex-wrap items-center justify-between gap-4 p-5">
            <div>
              <h2 className="text-sm font-semibold text-ink">Execute Patient-to-FHIR Exchange</h2>
              <p className="mt-1 text-xs text-mute">
                Use the Transformation workflow to convert a Concord patient into FHIR R4 resources, validate them, and submit to HAPI FHIR.
              </p>
            </div>
            <Link className="btn btn-primary" href="/fhir/transformation">
              <span>Open FHIR Transformation</span>
              <ArrowRight aria-hidden className="h-4 w-4" />
            </Link>
          </section>

          {/* 3. Available API Endpoints */}
          <section className="grid gap-4 lg:grid-cols-2">
            {ENDPOINT_GROUPS.map((g) => (
              <div key={g.group} className="panel overflow-hidden">
                <div className="border-b border-line bg-canvas/40 px-5 py-3">
                  <h2 className="text-sm font-semibold text-ink">{g.group}</h2>
                </div>
                <ul className="divide-y divide-line">
                  {g.endpoints.map((ep) => (
                    <li key={ep.path} className="flex items-start justify-between gap-3 px-5 py-3">
                      <div className="min-w-0">
                        <div className="flex items-center gap-2">
                          <Status tone={ep.method === "GET" ? "info" : "ok"}>{ep.method}</Status>
                          <code className="truncate font-mono text-xs font-semibold text-ink">
                            {ep.path}
                          </code>
                        </div>
                        <p className="mt-1 text-xs text-mute">{ep.desc}</p>
                      </div>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </section>
        </>
      )}
    </div>
  );
}

export default function ExchangePage() {
  return isMock ? <DemoExchangePage /> : <LiveExchangePage />;
}
