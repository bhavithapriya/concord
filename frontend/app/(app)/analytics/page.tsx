"use client";
import { useCallback, useEffect, useState } from "react";
import { PageHeader } from "@/components/layout/PageHeader";
import { BarChart, HBars, LineChart, Panel } from "@/components/healthcare/Charts";
import { ErrorState } from "@/components/ui/EmptyState";
import { Skeleton } from "@/components/ui/Skeleton";
import { api, ApiError, isMock, type DashboardSummary } from "@/lib/api";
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
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setSummary(await api.getDashboardSummary());
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Unable to load live analytics.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const totalMatches = summary?.matching.total ?? 0;
  const matchCount = summary?.matching.by_decision?.MATCH ?? 0;
  const reviewCount = summary?.reviews.pending ?? 0;
  const completedReviews = summary?.reviews.completed ?? 0;
  const autoMatchRate = totalMatches > 0 ? `${((matchCount / totalMatches) * 100).toFixed(1)}%` : "0.0%";

  const hospitalRows: [string, string, number][] = Object.entries(summary?.sources.by_hospital ?? {}).map(([name, count]) => [
    name,
    String(count),
    summary?.sources.total ? Math.round((count / summary.sources.total) * 100) : 0,
  ]);

  const reviewRows: [string, string, number][] = [
    ["Human MATCH", String(summary?.reviews.human_match ?? 0), completedReviews ? Math.round(((summary?.reviews.human_match ?? 0) / completedReviews) * 100) : 0],
    ["Human NO_MATCH", String(summary?.reviews.human_no_match ?? 0), completedReviews ? Math.round(((summary?.reviews.human_no_match ?? 0) / completedReviews) * 100) : 0],
    ["Pending REVIEW", String(reviewCount), totalMatches ? Math.round((reviewCount / totalMatches) * 100) : 0],
  ];

  return (
    <>
      <PageHeader title="Analytics" description="Live PostgreSQL & HAPI FHIR metrics." />
      {error ? <ErrorState message={error} onRetry={() => void load()} /> : loading ? <Skeleton rows={6} /> : summary && (
        <>
          <dl className="panel animate-fade-in mb-4 grid grid-cols-2 lg:grid-cols-4">
            {[
              ["Current MATCH share", autoMatchRate, `${matchCount} of ${totalMatches} match results`],
              ["Pending human reviews", String(reviewCount), "Awaiting reviewer decision"],
              ["Completed reviews", String(completedReviews), `${summary.feedback.total} feedback entries`],
              ["FHIR resources", String(summary.fhir.total_resources), `HAPI status: ${summary.fhir.status}`],
            ].map(([l, v, s]) => (
              <div key={l} className="border-b border-r border-line p-4 lg:border-b-0">
                <dt className="text-xs text-mute">{l}</dt>
                <dd className="text-2xl font-semibold">{v}</dd>
                <div className="text-xs text-mute">{s}</div>
              </div>
            ))}
          </dl>
          <div className="grid gap-4 lg:grid-cols-2">
            <Panel title="Hospital source record share" note="Live counts from PostgreSQL patient_sources">
              {hospitalRows.length ? <HBars rows={hospitalRows} /> : <p className="p-4 text-sm text-mute">No hospital source records ingested yet.</p>}
            </Panel>
            <Panel title="Human review breakdown" note="Live counts from PostgreSQL review_records and match_results">
              <HBars rows={reviewRows} />
            </Panel>
          </div>
          <p className="mt-4 text-xs text-mute">Live PostgreSQL aggregates. Time-series trend charts require a historical metrics store.</p>
        </>
      )}
    </>
  );
}

export default function AnalyticsPage() {
  return isMock ? <DemoAnalyticsPage /> : <LiveAnalyticsPage />;
}
