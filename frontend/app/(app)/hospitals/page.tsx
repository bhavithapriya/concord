"use client";
import { useCallback, useEffect, useState } from "react";
import clsx from "clsx";
import { PageHeader } from "@/components/layout/PageHeader";
import { ErrorState } from "@/components/ui/EmptyState";
import { Skeleton } from "@/components/ui/Skeleton";
import { Status } from "@/components/ui/Status";
import { api, ApiError, isMock, type DashboardSummary, type SystemHealth } from "@/lib/api";
import { HOSPITALS } from "@/lib/mock2";

const plain = ["Connected", "Healthy", "Valid"];
const cell = (s: string) => (plain.includes(s) ? s : <Status tone={s === "Invalid" ? "err" : "warn"}>{s}</Status>);

function DemoHospitalsPage() {
  return (
    <>
      <PageHeader title="Hospitals" description="Connected hospitals and exchange health." />
      <section role="alert" className="panel mb-4 border-l-[3px] border-l-warn"><div className="flex items-center justify-between p-3.5"><h2 className="font-semibold">Hospital C connection degraded</h2><Status tone="warn">Degraded</Status></div><p className="px-3.5 pb-3.5 text-mute">Last successful exchange was 2 h 15 min ago. 312 records are waiting to be sent. Contact the hospital&apos;s integration team to check the connection.</p></section>
      <section className="panel mb-4"><div className="flex justify-between border-b border-line p-3.5"><h2 className="font-semibold">Interoperability network</h2><span className="text-xs text-mute">Hospital C connection degraded</span></div>
        <svg viewBox="0 0 520 200" width="100%" role="img" aria-label="Hospital A and Hospital B connected to CONCORD. Hospital C connection degraded." className="p-3 text-ink">
          <g className="fill-surf stroke-line"><rect x="15" y="65" width="130" height="50" rx="8" /><rect x="375" y="65" width="130" height="50" rx="8" /></g><rect x="195" y="148" width="130" height="46" rx="8" fill="var(--surf)" stroke="var(--warn)" strokeWidth="2" /><rect x="195" y="55" width="130" height="62" rx="10" fill="var(--hub)" />
          <path d="M145 90H195M325 90H375" stroke="var(--accent)" strokeWidth="2" strokeDasharray="6 8" fill="none" className="motion-safe:animate-[dash_1.2s_linear_infinite]" /><path d="M260 117V148" stroke="var(--warn)" strokeWidth="2" strokeDasharray="2 5" fill="none" />
          <g fill="currentColor" fontSize="13" fontWeight="600"><text x="30" y="88">Hospital A</text><text x="390" y="88">Hospital B</text><text x="210" y="168">Hospital C</text></g>
          <g fill="var(--tx2)" fontSize="11"><text x="30" y="104">Connected</text><text x="390" y="104">Connected</text><text x="268" y="137" fill="var(--warn)">No transfer</text></g><text x="210" y="184" fontSize="11" fontWeight="600" fill="var(--warn)">Degraded</text>
          <text x="260" y="92" textAnchor="middle" fontSize="13" fontWeight="600" fill="var(--hubtx)" letterSpacing="1">CONCORD</text>
        </svg></section>
      <section className="panel"><div className="overflow-x-auto"><table className="w-full text-[13px]"><thead><tr>{["Hospital", "Connection", "FHIR status", "Last exchange", "Records processed", "Validation", "API health"].map((h) => <th key={h} scope="col" className="th">{h}</th>)}</tr></thead>
        <tbody>{HOSPITALS.map((h) => <tr key={h.name} className={clsx(h.connection === "Degraded" && "bg-warnbg")}><td className="td">{h.name}</td><td className="td">{cell(h.connection)}</td><td className="td">{cell(h.fhir)}</td><td className="td">{h.last}</td><td className="td">{h.records.toLocaleString()}</td><td className="td">{cell(h.validation)}</td><td className="td">{cell(h.api)}</td></tr>)}</tbody></table></div></section>
      <p className="mt-4 text-xs text-mute">Synthetic data only.</p>
    </>
  );
}

function LiveHospitalsPage() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [health, setHealth] = useState<SystemHealth | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [s, h] = await Promise.all([api.getDashboardSummary(), api.getSystemHealth()]);
      setSummary(s);
      setHealth(h);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Unable to load hospital network status.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const hospitals = Object.entries(summary?.sources.by_hospital ?? {});

  return (
    <>
      <PageHeader title="Hospitals" description="Live hospital source record counts and HAPI FHIR connectivity." />
      {error ? <ErrorState message={error} onRetry={() => void load()} /> : loading ? <Skeleton rows={5} /> : summary && (
        <section className="panel animate-fade-in">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line p-3.5">
            <h2 className="font-semibold">Connected hospital sources</h2>
            <Status tone={health?.services.hapi_fhir === "connected" ? "ok" : "warn"}>
              HAPI FHIR: {health?.services.hapi_fhir ?? "unknown"}
            </Status>
          </div>
          {hospitals.length === 0 ? (
            <p className="p-4 text-sm text-mute">No hospital source records have been ingested into PostgreSQL yet.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-[13px]">
                <thead>
                  <tr>
                    {["Source System", "Ingested Source Records", "Share of Total", "Database", "HAPI FHIR"].map((h) => (
                      <th key={h} scope="col" className="th">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {hospitals.map(([name, count]) => (
                    <tr key={name} className="hover:bg-canvas">
                      <td className="td font-medium">{name}</td>
                      <td className="td">{count.toLocaleString("en-IN")}</td>
                      <td className="td">{summary.sources.total ? `${((count / summary.sources.total) * 100).toFixed(1)}%` : "0.0%"}</td>
                      <td className="td"><Status tone={health?.services.database === "connected" ? "ok" : "err"}>{health?.services.database ?? "unknown"}</Status></td>
                      <td className="td"><Status tone={health?.services.hapi_fhir === "connected" ? "ok" : "warn"}>{health?.services.hapi_fhir ?? "unknown"}</Status></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      )}
    </>
  );
}

export default function HospitalsPage() {
  return isMock ? <DemoHospitalsPage /> : <LiveHospitalsPage />;
}
