"use client";
import { useCallback, useEffect, useState } from "react";
import { ClipboardCheck, Database, FileCode2, GitCompare, RefreshCw, Users } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { BarChart, HBars, LineChart, Panel } from "@/components/healthcare/Charts";
import { ConfidenceMeter } from "@/components/ui/ConfidenceMeter";
import { EmptyState, ErrorState } from "@/components/ui/EmptyState";
import { HospitalCard } from "@/components/ui/HospitalCard";
import { LoadingSkeleton } from "@/components/ui/LoadingSkeleton";
import { Skeleton } from "@/components/ui/Skeleton";
import { StatCard } from "@/components/ui/StatCard";
import { StatusBadge } from "@/components/ui/StatusBadge";
import {
  api,
  ApiError,
  isMock,
  listHospitals,
  type DashboardSummary,
  type HospitalRecord,
} from "@/lib/api";
import { canAccessRoute } from "@/lib/rbac";
import { useStore } from "@/lib/store";
import { SERIES } from "@/lib/mock2";

const M: [string, string, string][] = [
  ["Auto match rate", "91.2%", "up from 88.1%"],
  ["Human review rate", "6.4%", "800 cases"],
  ["False match rate", "0.3%", "from reviewer-rejected matches"],
  ["False non-match rate", "1.1%", "from later-confirmed links"],
];

function DemoAnalyticsPage() {
  return (
    <>
      <PageHeader title="Analytics" description="Identity resolution and FHIR exchange quality, last 14 days." />
      <dl className="panel mb-4 grid grid-cols-2 lg:grid-cols-4">{M.map(([l, v, s]) => <div key={l} className="border-b border-r border-line p-4 lg:border-b-0"><dt className="text-xs text-mute">{l}</dt><dd className="text-2xl font-semibold">{v}</dd><div className="text-xs text-mute">{s}</div></div>)}</dl>
      <div className="grid gap-4 lg:grid-cols-2">
        <Panel title="Is auto matching improving?" note="Auto match rate: 88.1% to 91.2%. Dashed line is an illustrative target." data={SERIES.auto} unit="%"><LineChart values={SERIES.auto} lo={87} hi={93} target={[90, "Target 90%"]} label="Auto match rate rose from 88.1% to 91.2% over 14 days" /></Panel>
        <Panel title="Which hospital sends the most uncertain records?" note="Human review rate by source hospital"><HBars rows={[["Hospital A", "5.1%", 51], ["Hospital B", "6.8%", 68], ["Hospital C", "9.7%", 97]]} /></Panel>
        <Panel title="How are reviews resolved?" note="800 reviewed cases, share of decisions"><HBars rows={[["Confirmed", "412", 51], ["Rejected", "318", 40], ["Escalated", "70", 9]]} /></Panel>
        <Panel title="Is exchange reliable?" note="FHIR exchange success: 97.9% to 98.9%. Dashed line is an illustrative target." data={SERIES.exch} unit="%"><LineChart values={SERIES.exch} lo={97} hi={99} target={[98, "Target 98%"]} label="FHIR exchange success stayed between 97.9% and 98.9%" /></Panel>
        <Panel title="Are validation failures falling?" note="Invalid resources per day: 9 to 3" data={SERIES.fails} unit=" invalid"><BarChart values={SERIES.fails} max={10} label="Daily invalid resources fell from 9 to 3" /></Panel>
      </div>
      <p className="mt-4 text-xs text-mute">Synthetic data. Rates need reviewer-confirmed sampling to be meaningful in production.</p>
    </>
  );
}

function LiveAnalyticsPage() {
  const { user } = useStore();
  const canViewHospitals = canAccessRoute(user?.role, "/hospitals");

  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [hospitals, setHospitals] = useState<HospitalRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [dash, hosp] = await Promise.all([
        api.getDashboardSummary(),
        canViewHospitals ? listHospitals().catch(() => []) : Promise.resolve([]),
      ]);
      setSummary(dash);
      setHospitals(hosp);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Unable to load live analytics.");
    } finally {
      setLoading(false);
    }
  }, [canViewHospitals]);

  useEffect(() => {
    void load();
  }, [load]);

  const totalMatches = summary?.matching.total ?? 0;
  const matchCount = summary?.matching.by_decision?.MATCH ?? 0;
  const noMatchCount = summary?.matching.by_decision?.NO_MATCH ?? 0;
  const reviewDecisionCount = summary?.matching.by_decision?.REVIEW ?? 0;
  const pendingReviews = summary?.reviews.pending ?? 0;
  const completedReviews = summary?.reviews.completed ?? 0;

  const pct = (n: number, denom: number) => (denom > 0 ? Math.round((n / denom) * 100) : 0);

  const hospitalRows: [string, string, number][] = Object.entries(
    summary?.sources.by_hospital ?? {}
  ).map(([name, count]) => [
    name,
    count.toLocaleString(),
    pct(count, summary?.sources.total ?? 0),
  ]);

  const reviewRows: [string, string, number][] = [
    ["Human MATCH", String(summary?.reviews.human_match ?? 0), pct(summary?.reviews.human_match ?? 0, completedReviews)],
    ["Human NO_MATCH", String(summary?.reviews.human_no_match ?? 0), pct(summary?.reviews.human_no_match ?? 0, completedReviews)],
    ["Pending REVIEW", String(pendingReviews), pct(pendingReviews, totalMatches)],
  ];

  const fhirStatus = summary?.fhir.status ?? "unavailable";
  const fhirTone = fhirStatus === "connected" ? "ok" : fhirStatus === "partial" ? "warn" : "err";

  return (
    <div className="space-y-6">
      <PageHeader
        title="Analytics & Insights"
        description="Live PostgreSQL identity resolution, hospital ingestion, and HAPI FHIR R4 metrics."
      >
        <button type="button" className="btn" disabled={loading} onClick={() => void load()}>
          <RefreshCw aria-hidden className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
          <span>{loading ? "Refreshing…" : "Refresh"}</span>
        </button>
      </PageHeader>

      {error ? (
        <section className="panel">
          <ErrorState message={error} onRetry={() => void load()} />
        </section>
      ) : loading && !summary ? (
        <section className="panel p-4">
          <LoadingSkeleton rows={6} />
        </section>
      ) : (
        summary && (
          <>
            {/* A. Overview Metrics */}
            <section aria-label="Overview metrics" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <StatCard
                label="Total Patients"
                value={summary.patients.total}
                description="Master patient records in PostgreSQL"
                icon={Users}
              />
              <StatCard
                label="Patient Sources"
                value={summary.sources.total}
                description="Ingested hospital source records"
                icon={Database}
              />
              <StatCard
                label="Matching Attempts"
                value={totalMatches}
                description={`${matchCount} MATCH · ${noMatchCount} NO_MATCH · ${reviewDecisionCount} REVIEW`}
                icon={GitCompare}
              />
              <StatCard
                label="Pending Human Reviews"
                value={pendingReviews}
                description={`${completedReviews} completed · ${summary.feedback.total} feedback`}
                trend={pendingReviews > 0 ? "Open" : "Clear"}
                trendTone={pendingReviews > 0 ? "warn" : "ok"}
                icon={ClipboardCheck}
              />
            </section>

            {/* B. Identity Matching Analytics */}
            <div className="grid gap-6 lg:grid-cols-2">
              <section className="panel p-5">
                <div className="mb-4 flex items-center justify-between">
                  <div>
                    <h2 className="text-sm font-semibold text-ink">Identity Matching Distribution</h2>
                    <p className="text-xs text-mute">MATCH / NO_MATCH / REVIEW across {totalMatches.toLocaleString()} results</p>
                  </div>
                </div>
                <div className="space-y-4">
                  <div>
                    <div className="mb-1 flex items-center justify-between text-xs">
                      <StatusBadge tone="ok">MATCH</StatusBadge>
                      <span className="font-semibold text-ink">{matchCount.toLocaleString()} ({pct(matchCount, totalMatches)}%)</span>
                    </div>
                    <ConfidenceMeter value={pct(matchCount, totalMatches)} showValue={false} matchThreshold={50} />
                  </div>
                  <div>
                    <div className="mb-1 flex items-center justify-between text-xs">
                      <StatusBadge tone="warn">REVIEW</StatusBadge>
                      <span className="font-semibold text-ink">{reviewDecisionCount.toLocaleString()} ({pct(reviewDecisionCount, totalMatches)}%)</span>
                    </div>
                    <ConfidenceMeter value={pct(reviewDecisionCount, totalMatches)} showValue={false} rejectThreshold={0} matchThreshold={101} />
                  </div>
                  <div>
                    <div className="mb-1 flex items-center justify-between text-xs">
                      <StatusBadge tone="err">NO_MATCH</StatusBadge>
                      <span className="font-semibold text-ink">{noMatchCount.toLocaleString()} ({pct(noMatchCount, totalMatches)}%)</span>
                    </div>
                    <ConfidenceMeter value={pct(noMatchCount, totalMatches)} showValue={false} rejectThreshold={101} matchThreshold={101} />
                  </div>
                </div>
              </section>

              <Panel title="Human Review Outcomes" note="Live counts from PostgreSQL review_records and match_results">
                <HBars rows={reviewRows} />
              </Panel>
            </div>

            {/* C. Hospital Analytics */}
            <div className="grid gap-6 lg:grid-cols-12">
              <div className={canViewHospitals && hospitals.length ? "lg:col-span-5" : "lg:col-span-12"}>
                <Panel title="Records Ingested by Hospital" note="Live counts from PostgreSQL patient_sources">
                  {hospitalRows.length ? (
                    <HBars rows={hospitalRows} />
                  ) : (
                    <EmptyState title="No hospital records ingested yet" />
                  )}
                </Panel>
              </div>

              {canViewHospitals && hospitals.length > 0 && (
                <section className="panel p-5 lg:col-span-7">
                  <h2 className="mb-3 text-sm font-semibold text-ink">Hospital Registry Status &amp; Sync</h2>
                  <div className="grid gap-3 sm:grid-cols-2">
                    {hospitals.map((h) => (
                      <HospitalCard
                        key={h.id}
                        name={h.name}
                        code={h.source_system}
                        status={h.status}
                        statusTone={h.status === "Connected" ? "ok" : h.status === "Error" ? "err" : "warn"}
                        patientCount={h.ingested_records_count}
                        lastSync={
                          h.last_successful_exchange
                            ? new Date(h.last_successful_exchange).toLocaleString()
                            : "Not synced"
                        }
                      />
                    ))}
                  </div>
                </section>
              )}
            </div>

            {/* D. FHIR Interoperability Analytics */}
            <section className="panel p-5">
              <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <FileCode2 aria-hidden className="h-4 w-4 text-action" />
                  <h2 className="text-sm font-semibold text-ink">FHIR R4 Interoperability Analytics</h2>
                </div>
                <StatusBadge tone={fhirTone}>
                  HAPI {fhirStatus.toUpperCase()} ·{" "}
                  {fhirStatus === "connected" || fhirStatus === "partial"
                    ? `${summary.fhir.total_resources.toLocaleString()} resources`
                    : "Unavailable"}
                </StatusBadge>
              </div>
              <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-7">
                {Object.entries(summary.fhir.resource_counts).map(([type, count]) => (
                  <div key={type} className="rounded-xl border border-line bg-canvas/60 px-3 py-2.5">
                    <div className="truncate text-xs text-mute">{type}</div>
                    <div className="mt-1 text-lg font-bold text-ink">
                      {count === null ? "Unavailable" : count.toLocaleString()}
                    </div>
                  </div>
                ))}
              </div>
            </section>

            {/* E. Data Quality & Clinical Completeness */}
            <section className="panel p-5">
              <h2 className="text-sm font-semibold text-ink">PostgreSQL Clinical Records</h2>
              <p className="mt-1 text-xs text-mute">
                Normalized clinical entities stored in PostgreSQL ({summary.clinical_records.total.toLocaleString()} total). Standalone missing-identifier or demographic-quality aggregates are not exposed by the current summary endpoint.
              </p>
              <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
                {[
                  ["Encounters", summary.clinical_records.encounters],
                  ["Conditions", summary.clinical_records.conditions],
                  ["Medications", summary.clinical_records.medications],
                  ["Observations", summary.clinical_records.observations],
                  ["Procedures", summary.clinical_records.procedures],
                  ["Allergies", summary.clinical_records.allergies],
                ].map(([label, val]) => (
                  <div key={String(label)} className="rounded-xl border border-line bg-canvas/60 px-3 py-2.5">
                    <div className="text-xs text-mute">{label}</div>
                    <div className="mt-1 text-lg font-bold text-ink">{Number(val).toLocaleString()}</div>
                  </div>
                ))}
              </div>
            </section>
          </>
        )
      )}
    </div>
  );
}

export default function AnalyticsPage() {
  return isMock ? <DemoAnalyticsPage /> : <LiveAnalyticsPage />;
}
