"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { Activity, CheckCircle2, RefreshCw, Search, ShieldAlert, ShieldCheck } from "lucide-react";

import { PageHeader } from "@/components/layout/PageHeader";
import { DataTable, type DataTableColumn } from "@/components/ui/DataTable";
import { EmptyState, ErrorState } from "@/components/ui/EmptyState";
import { LoadingSkeleton } from "@/components/ui/LoadingSkeleton";
import { Modal } from "@/components/ui/Modal";
import { StatCard } from "@/components/ui/StatCard";
import { StatusBadge } from "@/components/ui/StatusBadge";

import { api, ApiError, isMock } from "@/lib/api";
import { useMask, useStore } from "@/lib/store";
import type { AuditEvent, AuditVerificationResponse } from "@/lib/types";

const CATS = [
  "All",
  "Match approval",
  "Review decision",
  "Terminology mapping",
  "Configuration",
  "Transformation",
  "Exchange",
  "Record change",
  "Access",
  "FHIR Interoperability",
] as const;

const OUTCOMES = ["All", "Success", "Failed", "Denied"] as const;
const PAGE_SIZE = 15;

export default function AuditPage() {
  const { audit: mockAudit, user } = useStore();
  const mask = useMask();

  const [cat, setCat] = useState("All");
  const [outcomeFilter, setOutcomeFilter] = useState<(typeof OUTCOMES)[number]>("All");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(0);

  const [liveAudit, setLiveAudit] = useState<AuditEvent[]>([]);
  const [loading, setLoading] = useState(!isMock);
  const [error, setError] = useState<string | null>(null);
  const [verification, setVerification] = useState<AuditVerificationResponse | null>(null);
  const [verifying, setVerifying] = useState(false);
  const [selectedEvent, setSelectedEvent] = useState<AuditEvent | null>(null);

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

  const baseRows = isMock
    ? mockAudit.filter((a) => cat === "All" || a.category === cat)
    : liveAudit;

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return baseRows.filter((a) => {
      if (outcomeFilter !== "All" && a.result !== outcomeFilter) return false;
      if (!q) return true;
      return `${a.user} ${a.action} ${a.resource} ${a.category} ${a.session}`
        .toLowerCase()
        .includes(q);
    });
  }, [baseRows, outcomeFilter, search]);

  const pages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const cur = Math.min(page, pages - 1);
  const slice = filtered.slice(cur * PAGE_SIZE, cur * PAGE_SIZE + PAGE_SIZE);

  const successCount = baseRows.filter((a) => a.result === "Success").length;
  const failedOrDeniedCount = baseRows.filter((a) => a.result !== "Success").length;

  const columns: DataTableColumn<AuditEvent>[] = [
    {
      key: "timestamp",
      header: "Timestamp",
      render: (a) => <span className="whitespace-nowrap text-xs text-mute">{a.timestamp}</span>,
    },
    {
      key: "user",
      header: "Actor",
      render: (a) => <span className="font-medium text-ink">{a.user}</span>,
    },
    {
      key: "action",
      header: "Action",
      render: (a) => <span className="text-ink">{a.action}</span>,
    },
    {
      key: "resource",
      header: "Resource",
      render: (a) => <span className="font-mono text-xs text-ink">{a.resource || "—"}</span>,
    },
    {
      key: "result",
      header: "Outcome",
      render: (a) => (
        <StatusBadge tone={a.result === "Success" ? "ok" : a.result === "Failed" ? "err" : "warn"}>
          {a.result}
        </StatusBadge>
      ),
    },
    {
      key: "category",
      header: "Category",
      render: (a) => <span className="text-xs text-mute">{a.category}</span>,
    },
    {
      key: "session",
      header: "Session",
      render: (a) => <span className="font-mono text-xs text-mute">{a.session}</span>,
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Audit & Privacy"
        description="Tamper-evident hash-chained audit trail and PII privacy controls."
      >
        {!isMock && (
          <>
            <button
              type="button"
              className="btn"
              disabled={loading}
              onClick={() => void loadLiveAudit()}
            >
              <RefreshCw aria-hidden className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
              <span>{loading ? "Refreshing…" : "Refresh"}</span>
            </button>
            <button
              type="button"
              className="btn btn-primary"
              disabled={verifying}
              onClick={() => void verifyIntegrity()}
            >
              <ShieldCheck aria-hidden className="h-4 w-4" />
              <span>{verifying ? "Verifying…" : "Verify Hash Chain"}</span>
            </button>
          </>
        )}
      </PageHeader>

      {/* A. Security Overview */}
      <section aria-label="Security overview" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          label="Audit Events Loaded"
          value={baseRows.length}
          description="Append-only PostgreSQL audit records"
          icon={Activity}
        />
        <StatCard
          label="Successful Events"
          value={successCount}
          description="Authorized & completed operations"
          icon={CheckCircle2}
        />
        <StatCard
          label="Failed / Denied Events"
          value={failedOrDeniedCount}
          description="Rejected or unauthorized attempts"
          trend={failedOrDeniedCount > 0 ? "Review" : "Clear"}
          trendTone={failedOrDeniedCount > 0 ? "warn" : "ok"}
          icon={ShieldAlert}
        />
        <StatCard
          label="PII Masking"
          value={mask.revealed ? "Revealed" : "Masked"}
          description={`Role: ${user?.role ?? "Authenticated"} (read-only audit)`}
          icon={ShieldCheck}
        />
      </section>

      {/* E. Audit Integrity */}
      {verification && (
        <div
          role="status"
          className="panel animate-fade-in flex flex-wrap items-center justify-between gap-3 p-4 text-sm"
        >
          <div className="flex items-center gap-2.5">
            <StatusBadge tone={verification.verified ? "ok" : "err"}>
              {verification.verified ? "Hash Chain Verified" : "Integrity Check Failed"}
            </StatusBadge>
            <span className="text-mute">
              {verification.total_events.toLocaleString()} audit events checked
            </span>
          </div>
          {verification.error && <span className="text-xs text-err">{verification.error}</span>}
        </div>
      )}

      {/* B. Audit Event Explorer */}
      <section className="panel overflow-hidden">
        <div className="flex flex-wrap items-center gap-3 border-b border-line bg-canvas/40 p-4">
          <div className="flex min-w-[220px] flex-1 items-center gap-2 rounded-lg border border-line bg-surf px-3 py-1.5 focus-within:border-action">
            <Search aria-hidden className="h-4 w-4 shrink-0 text-mute" />
            <input
              type="search"
              aria-label="Search audit events"
              placeholder="Search by actor, action, resource, or session..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(0);
              }}
              className="min-w-0 flex-1 bg-transparent text-sm text-ink placeholder:text-mute outline-none"
            />
          </div>

          <label className="flex items-center gap-1.5 text-xs font-medium text-mute">
            <span>Category</span>
            <select
              aria-label="Filter by audit category"
              className="rounded-lg border border-line bg-surf px-2.5 py-1.5 text-xs font-medium text-ink"
              value={cat}
              onChange={(e) => {
                setCat(e.target.value);
                setPage(0);
              }}
            >
              {CATS.map((c) => (
                <option key={c}>{c}</option>
              ))}
            </select>
          </label>

          <label className="flex items-center gap-1.5 text-xs font-medium text-mute">
            <span>Outcome</span>
            <select
              aria-label="Filter by outcome"
              className="rounded-lg border border-line bg-surf px-2.5 py-1.5 text-xs font-medium text-ink"
              value={outcomeFilter}
              onChange={(e) => {
                setOutcomeFilter(e.target.value as (typeof OUTCOMES)[number]);
                setPage(0);
              }}
            >
              {OUTCOMES.map((o) => (
                <option key={o}>{o}</option>
              ))}
            </select>
          </label>
        </div>

        {error ? (
          <ErrorState message={error} onRetry={() => void loadLiveAudit()} />
        ) : loading ? (
          <LoadingSkeleton rows={6} />
        ) : slice.length === 0 ? (
          <EmptyState
            title="No audit events found"
            hint="Adjust your search query, category, or outcome filter."
            action={
              <button
                type="button"
                className="btn"
                onClick={() => {
                  setSearch("");
                  setCat("All");
                  setOutcomeFilter("All");
                  setPage(0);
                }}
              >
                Clear filters
              </button>
            }
          />
        ) : (
          <>
            <DataTable
              columns={columns}
              rows={slice}
              rowKey={(a) => a.id}
              onRowClick={(a) => setSelectedEvent(a)}
              className="rounded-none border-0"
            />
            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-line bg-canvas/30 px-4 py-3 text-xs text-mute">
              <span>
                Showing <strong>{cur * PAGE_SIZE + 1}</strong>–
                <strong>{cur * PAGE_SIZE + slice.length}</strong> of{" "}
                <strong>{filtered.length}</strong> events
              </span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  className="btn px-3 py-1 text-xs"
                  disabled={cur === 0}
                  onClick={() => setPage(cur - 1)}
                >
                  Previous
                </button>
                <span className="px-1 font-medium text-ink">
                  Page {cur + 1} of {pages}
                </span>
                <button
                  type="button"
                  className="btn px-3 py-1 text-xs"
                  disabled={cur >= pages - 1}
                  onClick={() => setPage(cur + 1)}
                >
                  Next
                </button>
              </div>
            </div>
          </>
        )}
      </section>

      <p className="text-xs text-mute">
        Tamper-evident, append-only hash-chained audit trail. Audit records cannot be modified or deleted.
      </p>

      {/* C. Audit Event Details Modal */}
      <Modal
        open={selectedEvent !== null}
        title="Audit Event Details"
        onClose={() => setSelectedEvent(null)}
      >
        {selectedEvent && (
          <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-2.5 text-xs">
            <dt className="text-mute">Event ID</dt>
            <dd className="break-all font-mono text-ink">{selectedEvent.id}</dd>
            <dt className="text-mute">Timestamp</dt>
            <dd className="text-ink">{selectedEvent.timestamp}</dd>
            <dt className="text-mute">Actor</dt>
            <dd className="font-semibold text-ink">{selectedEvent.user}</dd>
            <dt className="text-mute">Action</dt>
            <dd className="text-ink">{selectedEvent.action}</dd>
            <dt className="text-mute">Category</dt>
            <dd className="text-ink">{selectedEvent.category}</dd>
            <dt className="text-mute">Resource</dt>
            <dd className="break-all font-mono text-ink">{selectedEvent.resource || "—"}</dd>
            <dt className="text-mute">Outcome</dt>
            <dd>
              <StatusBadge
                tone={
                  selectedEvent.result === "Success"
                    ? "ok"
                    : selectedEvent.result === "Failed"
                      ? "err"
                      : "warn"
                }
              >
                {selectedEvent.result}
              </StatusBadge>
            </dd>
            <dt className="text-mute">Session</dt>
            <dd className="break-all font-mono text-ink">{selectedEvent.session}</dd>
          </dl>
        )}
      </Modal>
    </div>
  );
}
