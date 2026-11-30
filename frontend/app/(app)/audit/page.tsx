"use client";
import { useCallback, useEffect, useState } from "react";
import { PageHeader } from "@/components/layout/PageHeader";
import { EmptyState, ErrorState } from "@/components/ui/EmptyState";
import { Skeleton } from "@/components/ui/Skeleton";
import { Status } from "@/components/ui/Status";
import { api, ApiError, isMock } from "@/lib/api";
import { useStore } from "@/lib/store";
import type { AuditEvent, AuditVerificationResponse } from "@/lib/types";

const CATS = ["All", "Match approval", "Review decision", "Terminology mapping", "Configuration", "Transformation", "Exchange", "Record change", "Access", "FHIR Interoperability"];

export default function AuditPage() {
  const { audit: mockAudit } = useStore();
  const [cat, setCat] = useState("All");
  const [liveAudit, setLiveAudit] = useState<AuditEvent[]>([]);
  const [loading, setLoading] = useState(!isMock);
  const [error, setError] = useState<string | null>(null);
  const [verification, setVerification] = useState<AuditVerificationResponse | null>(null);
  const [verifying, setVerifying] = useState(false);

  const loadLiveAudit = useCallback(async () => {
    if (isMock) return;
    setLoading(true);
    setError(null);
    try {
      const events = await api.listAuditEvents(cat === "All" ? undefined : cat, undefined, 200);
      setLiveAudit(events);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Unable to load audit log.");
    } finally {
      setLoading(false);
    }
  }, [cat]);

  useEffect(() => {
    void loadLiveAudit();
  }, [loadLiveAudit]);

  const verifyIntegrity = async () => {
    if (verifying) return;
    setVerifying(true);
    try {
      setVerification(await api.verifyAuditIntegrity());
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Audit integrity check failed.");
    } finally {
      setVerifying(false);
    }
  };

  const rows = isMock ? mockAudit.filter((a) => cat === "All" || a.category === cat) : liveAudit;

  return (
    <>
      <PageHeader title="Audit & Privacy" description="Who accessed or changed what, and when.">
        {!isMock && (
          <button className="btn" disabled={verifying} onClick={() => void verifyIntegrity()}>
            {verifying ? "Verifying…" : "Verify hash chain"}
          </button>
        )}
      </PageHeader>
      {verification && (
        <div role="status" className="panel animate-fade-in mb-4 flex flex-wrap items-center justify-between gap-2 p-3.5 text-sm">
          <div className="flex items-center gap-2">
            <Status tone={verification.verified ? "ok" : "err"}>
              {verification.verified ? "Hash chain verified" : "Integrity check failed"}
            </Status>
            <span className="text-mute">{verification.total_events} audit events checked</span>
          </div>
          {verification.error && <span className="text-xs text-err">{verification.error}</span>}
        </div>
      )}
      <section className="panel animate-fade-in">
        <div className="flex flex-wrap items-center gap-3 border-b border-line p-3">
          <Status tone="ok">Privacy protected</Status>
          <Status tone="ok">FHIR R4</Status>
          <Status tone="ok">Access logged</Status>
          <span className="flex-1" />
          <label className="text-xs text-mute">Category
            <select className="ml-1 rounded border border-line bg-surf px-2 py-1 text-sm text-ink" value={cat} onChange={(e) => setCat(e.target.value)}>
              {CATS.map((c) => <option key={c}>{c}</option>)}
            </select>
          </label>
        </div>
        {error ? <ErrorState message={error} onRetry={() => void loadLiveAudit()} /> : loading ? <Skeleton rows={6} /> : rows.length === 0 ? <EmptyState title="No audit events in this category." /> : (
          <div className="max-h-[70vh] overflow-auto">
            <table className="w-full text-[13px]">
              <thead><tr>{["Timestamp", "User", "Action", "Resource", "Result", "Category", "Session"].map((h) => <th key={h} scope="col" className="th sticky top-0 bg-surf">{h}</th>)}</tr></thead>
              <tbody>{rows.map((a) => (
                <tr key={a.id} className="hover:bg-canvas">
                  <td className="td whitespace-nowrap">{a.timestamp}</td>
                  <td className="td">{a.user}</td>
                  <td className="td">{a.action}</td>
                  <td className="td">{a.resource}</td>
                  <td className="td">{a.result === "Success" ? "Success" : <Status tone={a.result === "Failed" ? "err" : "warn"}>{a.result}</Status>}</td>
                  <td className="td">{a.category}</td>
                  <td className="td font-mono text-xs">{a.session}</td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        )}
      </section>
      <p className="mt-4 text-xs text-mute">Tamper-evident hash-chained audit trail. Values are rendered as text, never as HTML.</p>
    </>
  );
}
