"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  Activity,
  ArrowRight,
  Building2,
  ClipboardCheck,
  Database,
  FileCode2,
  GitCompare,
  RefreshCw,
  ShieldCheck,
  Users,
} from "lucide-react";

import { PageHeader } from "@/components/layout/PageHeader";
import { ConfidenceMeter } from "@/components/ui/ConfidenceMeter";
import { EmptyState, ErrorState } from "@/components/ui/EmptyState";
import { HospitalCard } from "@/components/ui/HospitalCard";
import { LoadingSkeleton } from "@/components/ui/LoadingSkeleton";
import { StatCard } from "@/components/ui/StatCard";
import { StatusBadge } from "@/components/ui/StatusBadge";

import {
  api,
  isMock,
  listHospitals,
  type DashboardSummary,
  type HospitalRecord,
  type SystemHealth,
} from "@/lib/api";
import { canAccessRoute } from "@/lib/rbac";
import { useStore } from "@/lib/store";
import type { AuditEvent, PendingReview, Role } from "@/lib/types";

const SYSTEM_HEALTH_ROLES: readonly Role[] = [
  "Administrator",
  "Interoperability Operator",
  "Auditor",
];

const FHIR_RESOURCE_TYPES = [
  { key: "Patient", label: "Patients" },
  { key: "Encounter", label: "Encounters" },
  { key: "Condition", label: "Conditions" },
  { key: "Observation", label: "Observations" },
  { key: "Medication", label: "Medications" },
  { key: "Procedure", label: "Procedures" },
  { key: "AllergyIntolerance", label: "Allergies" },
] as const;

export default function OverviewPage() {
  const { user } = useStore();
  const canViewSystemHealth = !!user?.role && SYSTEM_HEALTH_ROLES.includes(user.role);
  const canViewReviews = canAccessRoute(user?.role, "/review");
  const canViewHospitals = canAccessRoute(user?.role, "/hospitals");
  const canViewAudit = canAccessRoute(user?.role, "/audit");

  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [systemHealth, setSystemHealth] = useState<SystemHealth | null>(null);
  const [healthLoading, setHealthLoading] = useState(canViewSystemHealth);
  const [healthError, setHealthError] = useState<string | null>(null);

  const [pendingReviews, setPendingReviews] = useState<PendingReview[]>([]);
  const [reviewsError, setReviewsError] = useState<string | null>(null);

  const [hospitals, setHospitals] = useState<HospitalRecord[]>([]);
  const [hospitalsError, setHospitalsError] = useState<string | null>(null);

  const [auditEvents, setAuditEvents] = useState<AuditEvent[]>([]);
  const [auditError, setAuditError] = useState<string | null>(null);

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    setReviewsError(null);
    setHospitalsError(null);
    setAuditError(null);

    if (canViewSystemHealth) {
      setHealthLoading(true);
      setHealthError(null);
    } else {
      setSystemHealth(null);
      setHealthError(null);
      setHealthLoading(false);
    }

    const [
      dashboardResult,
      healthResult,
      reviewsResult,
      hospitalsResult,
      auditResult,
    ] = await Promise.allSettled([
      api.getDashboardSummary(),
      canViewSystemHealth ? api.getSystemHealth() : Promise.resolve(null),
      canViewReviews && !isMock ? api.getPendingReviews(5, 0) : Promise.resolve(null),
      canViewHospitals && !isMock ? listHospitals() : Promise.resolve(null),
      canViewAudit && !isMock ? api.listAuditEvents(undefined, undefined, 5) : Promise.resolve(null),
    ]);

    if (dashboardResult.status === "fulfilled") {
      setSummary(dashboardResult.value);
    } else {
      setError(
        dashboardResult.reason instanceof Error
          ? dashboardResult.reason.message
          : "Unable to load dashboard statistics."
      );
    }

    if (canViewSystemHealth) {
      if (healthResult.status === "fulfilled") {
        setSystemHealth(healthResult.value);
      } else {
        setHealthError(
          healthResult.reason instanceof Error
            ? healthResult.reason.message
            : "Unable to retrieve system health."
        );
      }
      setHealthLoading(false);
    }

    if (canViewReviews && !isMock) {
      if (reviewsResult.status === "fulfilled" && reviewsResult.value) {
        setPendingReviews(reviewsResult.value.items);
      } else if (reviewsResult.status === "rejected") {
        setReviewsError(
          reviewsResult.reason instanceof Error
            ? reviewsResult.reason.message
            : "Unable to load pending review queue."
        );
      }
    }

    if (canViewHospitals && !isMock) {
      if (hospitalsResult.status === "fulfilled" && hospitalsResult.value) {
        setHospitals(hospitalsResult.value);
      } else if (hospitalsResult.status === "rejected") {
        setHospitalsError(
          hospitalsResult.reason instanceof Error
            ? hospitalsResult.reason.message
            : "Unable to load connected hospitals."
        );
      }
    }

    if (canViewAudit && !isMock) {
      if (auditResult.status === "fulfilled" && auditResult.value) {
        setAuditEvents(auditResult.value.slice(0, 5));
      } else if (auditResult.status === "rejected") {
        setAuditError(
          auditResult.reason instanceof Error
            ? auditResult.reason.message
            : "Unable to load recent audit events."
        );
      }
    }

    setLoading(false);
  }, [canViewSystemHealth, canViewReviews, canViewHospitals, canViewAudit]);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  useEffect(() => {
    const onReviewsUpdated = () => {
      void loadDashboard();
    };
    window.addEventListener("concord:reviews-updated", onReviewsUpdated);
    return () => window.removeEventListener("concord:reviews-updated", onReviewsUpdated);
  }, [loadDashboard]);

  const hospitalEntries = Object.entries(summary?.sources.by_hospital ?? {});
  const byDecision = summary?.matching.by_decision ?? {};
  const matchCount = byDecision.MATCH ?? 0;
  const reviewCount = byDecision.REVIEW ?? 0;
  const noMatchCount = byDecision.NO_MATCH ?? 0;
  const matchingTotal = summary?.matching.total ?? 0;

  const autoMatchRate = matchingTotal > 0 ? Math.round((matchCount / matchingTotal) * 100) : 0;
  const reviewRate = matchingTotal > 0 ? Math.round((reviewCount / matchingTotal) * 100) : 0;
  const noMatchRate = matchingTotal > 0 ? Math.round((noMatchCount / matchingTotal) * 100) : 0;

  const clinicalRows = [
    { label: "Encounters", count: summary?.clinical_records.encounters ?? 0 },
    { label: "Conditions", count: summary?.clinical_records.conditions ?? 0 },
    { label: "Medications", count: summary?.clinical_records.medications ?? 0 },
    { label: "Observations", count: summary?.clinical_records.observations ?? 0 },
    { label: "Procedures", count: summary?.clinical_records.procedures ?? 0 },
    { label: "Allergies", count: summary?.clinical_records.allergies ?? 0 },
  ];

  const fhirData = summary?.fhir;
  const fhirStatusTone =
    fhirData?.status === "connected" ? "ok" : fhirData?.status === "partial" ? "warn" : "err";

  const systemStatusTone =
    systemHealth?.overall_status === "healthy"
      ? "ok"
      : systemHealth?.overall_status === "degraded"
        ? "warn"
        : "err";

  const systemServices = [
    { name: "FastAPI Backend", value: systemHealth?.services.backend, expected: "healthy" },
    { name: "PostgreSQL Database", value: systemHealth?.services.database, expected: "connected" },
    { name: "HAPI FHIR R4", value: systemHealth?.services.hapi_fhir, expected: "connected" },
  ];

  const isPreIngestion =
    !!summary &&
    summary.patients.total === 0 &&
    summary.sources.total === 0 &&
    summary.clinical_records.total === 0;

  return (
    <div className="space-y-6">
      {/* 1. Welcome Header & User Information */}
      <PageHeader
        title={`Welcome back, ${user?.name ?? "User"}`}
        description="Live healthcare interoperability, identity matching, and FHIR R4 exchange overview."
      >
        {user?.role && <StatusBadge tone="info">{user.role}</StatusBadge>}
        <button
          type="button"
          onClick={() => void loadDashboard()}
          disabled={loading || healthLoading}
          className="btn"
        >
          <RefreshCw
            aria-hidden
            className={`h-4 w-4 ${loading || healthLoading ? "animate-spin" : ""}`}
          />
          <span>{loading || healthLoading ? "Refreshing…" : "Refresh"}</span>
        </button>
      </PageHeader>

      {error && (
        <section className="panel">
          <ErrorState message={error} onRetry={() => void loadDashboard()} />
        </section>
      )}

      {/* 2. Patient & Platform KPI Statistics */}
      <section aria-label="Key platform metrics" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          label="Patients Processed"
          value={loading && !summary ? "—" : summary?.patients.total ?? 0}
          description="Master patient records in PostgreSQL"
          icon={Users}
          href={canAccessRoute(user?.role, "/patients") ? "/patients" : undefined}
        />
        <StatCard
          label="Source Records"
          value={loading && !summary ? "—" : summary?.sources.total ?? 0}
          description="Ingested hospital records"
          icon={Database}
          href={canAccessRoute(user?.role, "/ingestion") ? "/ingestion" : undefined}
        />
        <StatCard
          label="Pending Human Review"
          value={loading && !summary ? "—" : summary?.reviews.pending ?? 0}
          description="Uncertain identity matches awaiting review"
          trend={
            summary && summary.reviews.pending > 0
              ? `${summary.reviews.pending} open`
              : summary
                ? "Clear"
                : undefined
          }
          trendTone={summary && summary.reviews.pending > 0 ? "warn" : "ok"}
          icon={ClipboardCheck}
          href={canViewReviews ? "/review" : undefined}
        />
        <StatCard
          label="FHIR R4 Resources"
          value={loading && !summary ? "—" : summary?.fhir.total_resources ?? 0}
          description="Live resources in HAPI FHIR R4"
          icon={FileCode2}
          href={
            canAccessRoute(user?.role, "/fhir/transformation") ? "/fhir/transformation" : undefined
          }
        />
      </section>

      {!summary && loading && (
        <section className="panel p-4">
          <LoadingSkeleton rows={5} />
        </section>
      )}

      {isPreIngestion && (
        <section className="panel">
          <EmptyState
            title="No hospital datasets ingested yet"
            hint="Ingest hospital records to populate patient counts, identity matching results, clinical distributions, and FHIR R4 resources."
            action={
              canAccessRoute(user?.role, "/ingestion") ? (
                <Link href="/ingestion" className="btn btn-primary">
                  Go to Data Ingestion
                </Link>
              ) : undefined
            }
          />
        </section>
      )}

      {summary && !isPreIngestion && (
        <>
          {/* 3 & 8. Identity Matching Statistics & Activity Trends */}
          <div className="grid gap-6 lg:grid-cols-12">
            <section className="panel flex flex-col justify-between lg:col-span-7">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line px-5 py-4">
                <div className="flex items-center gap-2.5">
                  <div className="grid h-8 w-8 place-items-center rounded-lg bg-infobg text-action">
                    <GitCompare aria-hidden className="h-4 w-4" />
                  </div>
                  <div>
                    <h2 className="text-sm font-semibold text-ink">
                      Identity Matching &amp; Activity Trends
                    </h2>
                    <p className="text-xs text-mute">
                      Stored LangGraph &amp; human-reviewed match decisions
                    </p>
                  </div>
                </div>
                <span className="text-xs font-semibold text-ink">
                  {matchingTotal.toLocaleString()} total
                </span>
              </div>

              <div className="space-y-4 p-5">
                {matchingTotal === 0 ? (
                  <p className="text-sm text-mute">No matching results recorded yet.</p>
                ) : (
                  <>
                    <div className="grid gap-3 sm:grid-cols-3">
                      <div className="rounded-xl border border-line bg-canvas/60 p-3.5">
                        <div className="flex items-center justify-between">
                          <span className="text-xs font-medium text-mute">MATCH</span>
                          <StatusBadge tone="ok">{autoMatchRate}%</StatusBadge>
                        </div>
                        <div className="mt-2 text-2xl font-bold text-ink">
                          {matchCount.toLocaleString()}
                        </div>
                        <ConfidenceMeter
                          value={autoMatchRate}
                          showValue={false}
                          matchThreshold={50}
                          className="mt-2.5"
                        />
                      </div>

                      <div className="rounded-xl border border-line bg-canvas/60 p-3.5">
                        <div className="flex items-center justify-between">
                          <span className="text-xs font-medium text-mute">REVIEW</span>
                          <StatusBadge tone="warn">{reviewRate}%</StatusBadge>
                        </div>
                        <div className="mt-2 text-2xl font-bold text-ink">
                          {reviewCount.toLocaleString()}
                        </div>
                        <ConfidenceMeter
                          value={reviewRate}
                          showValue={false}
                          rejectThreshold={0}
                          matchThreshold={101}
                          className="mt-2.5"
                        />
                      </div>

                      <div className="rounded-xl border border-line bg-canvas/60 p-3.5">
                        <div className="flex items-center justify-between">
                          <span className="text-xs font-medium text-mute">NO MATCH</span>
                          <StatusBadge tone="err">{noMatchRate}%</StatusBadge>
                        </div>
                        <div className="mt-2 text-2xl font-bold text-ink">
                          {noMatchCount.toLocaleString()}
                        </div>
                        <ConfidenceMeter
                          value={noMatchRate}
                          showValue={false}
                          rejectThreshold={101}
                          matchThreshold={101}
                          className="mt-2.5"
                        />
                      </div>
                    </div>

                    <div className="grid grid-cols-2 gap-3 border-t border-line pt-4 sm:grid-cols-4">
                      <div>
                        <div className="text-xs text-mute">Completed Reviews</div>
                        <div className="mt-0.5 text-base font-semibold text-ink">
                          {summary.reviews.completed.toLocaleString()}
                        </div>
                      </div>
                      <div>
                        <div className="text-xs text-mute">Human Match</div>
                        <div className="mt-0.5 text-base font-semibold text-ok">
                          {summary.reviews.human_match.toLocaleString()}
                        </div>
                      </div>
                      <div>
                        <div className="text-xs text-mute">Human No-Match</div>
                        <div className="mt-0.5 text-base font-semibold text-err">
                          {summary.reviews.human_no_match.toLocaleString()}
                        </div>
                      </div>
                      <div>
                        <div className="text-xs text-mute">Feedback Logged</div>
                        <div className="mt-0.5 text-base font-semibold text-ink">
                          {summary.feedback.total.toLocaleString()}
                        </div>
                      </div>
                    </div>
                  </>
                )}
              </div>
            </section>

            {/* 4. Pending Human-Review Queue (RBAC-protected) */}
            <section className="panel flex flex-col justify-between lg:col-span-5">
              <div className="flex items-center justify-between border-b border-line px-5 py-4">
                <div>
                  <h2 className="text-sm font-semibold text-ink">Pending Human-Review Queue</h2>
                  <p className="text-xs text-mute">
                    {canViewReviews
                      ? "Uncertain matches requiring clinical verification"
                      : "Summary restricted to Clinical Reviewers & Administrators"}
                  </p>
                </div>
                {canViewReviews && (
                  <Link
                    href="/review"
                    className="inline-flex items-center gap-1 text-xs font-semibold text-lnk hover:underline"
                  >
                    <span>Open queue</span>
                    <ArrowRight aria-hidden className="h-3.5 w-3.5" />
                  </Link>
                )}
              </div>

              <div className="flex-1 p-5">
                {!canViewReviews ? (
                  <div className="flex h-full flex-col items-center justify-center rounded-xl border border-dashed border-line bg-canvas/50 p-6 text-center">
                    <ShieldCheck aria-hidden className="mb-2 h-6 w-6 text-mute" />
                    <p className="text-sm font-medium text-ink">
                      {summary.reviews.pending.toLocaleString()} cases pending review
                    </p>
                    <p className="mt-1 text-xs text-mute">
                      Individual review cases are restricted by RBAC for your role ({user?.role}).
                    </p>
                  </div>
                ) : reviewsError ? (
                  <ErrorState message={reviewsError} onRetry={() => void loadDashboard()} />
                ) : pendingReviews.length === 0 ? (
                  <EmptyState
                    title="Review queue is clear"
                    hint="No uncertain patient matches are currently awaiting human decision."
                  />
                ) : (
                  <ul className="divide-y divide-line">
                    {pendingReviews.map((item) => {
                      const pct = Math.round(
                        item.confidence <= 1 ? item.confidence * 100 : item.confidence
                      );
                      return (
                        <li
                          key={item.match_result_id}
                          className="flex items-center justify-between gap-3 py-3 first:pt-0 last:pb-0"
                        >
                          <div className="min-w-0">
                            <div className="truncate text-sm font-medium text-ink">
                              {item.concord_patient_id_a} ↔ {item.concord_patient_id_b}
                            </div>
                            <div className="truncate text-xs text-mute">
                              {item.reason ?? "Confidence in review band"}
                            </div>
                          </div>
                          <div className="flex shrink-0 items-center gap-2">
                            <StatusBadge tone={pct >= 75 ? "warn" : "err"}>{pct}%</StatusBadge>
                            <Link
                              href={`/resolution?match_result_id=${encodeURIComponent(item.match_result_id)}`}
                              className="btn px-2.5 py-1 text-xs"
                            >
                              Review
                            </Link>
                          </div>
                        </li>
                      );
                    })}
                  </ul>
                )}
              </div>
            </section>
          </div>

          {/* 5. Hospital Connectivity Status */}
          <section className="panel">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line px-5 py-4">
              <div className="flex items-center gap-2.5">
                <div className="grid h-8 w-8 place-items-center rounded-lg bg-infobg text-action">
                  <Building2 aria-hidden className="h-4 w-4" />
                </div>
                <div>
                  <h2 className="text-sm font-semibold text-ink">Hospital Connectivity Status</h2>
                  <p className="text-xs text-mute">
                    Connected source systems and ingested record distribution
                  </p>
                </div>
              </div>
              {canViewHospitals && (
                <Link
                  href="/hospitals"
                  className="inline-flex items-center gap-1 text-xs font-semibold text-lnk hover:underline"
                >
                  <span>Manage hospitals</span>
                  <ArrowRight aria-hidden className="h-3.5 w-3.5" />
                </Link>
              )}
            </div>

            <div className="p-5">
              {canViewHospitals && hospitals.length > 0 ? (
                <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                  {hospitals.map((h) => {
                    const count =
                      summary.sources.by_hospital[h.name] ??
                      summary.sources.by_hospital[h.source_system] ??
                      h.ingested_records_count;
                    const tone =
                      h.status === "Connected"
                        ? "ok"
                        : h.status === "Error"
                          ? "err"
                          : h.status === "Disconnected"
                            ? "warn"
                            : "info";
                    return (
                      <HospitalCard
                        key={h.id}
                        name={h.name}
                        code={h.source_system}
                        status={h.status}
                        statusTone={tone}
                        patientCount={count}
                        lastSync={
                          h.last_successful_exchange
                            ? new Date(h.last_successful_exchange).toLocaleString()
                            : "Active"
                        }
                      />
                    );
                  })}
                </div>
              ) : hospitalsError ? (
                <ErrorState message={hospitalsError} onRetry={() => void loadDashboard()} />
              ) : hospitalEntries.length === 0 ? (
                <p className="text-sm text-mute">No hospital source records available.</p>
              ) : (
                <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                  {hospitalEntries.map(([hospital, count]) => (
                    <HospitalCard
                      key={hospital}
                      name={hospital}
                      status="Connected"
                      statusTone="ok"
                      patientCount={count}
                      lastSync="Live PostgreSQL"
                    />
                  ))}
                </div>
              )}
            </div>
          </section>

          {/* 6. FHIR Interoperability Activity & Clinical Records */}
          <div className="grid gap-6 lg:grid-cols-12">
            <section className="panel lg:col-span-7">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line px-5 py-4">
                <div>
                  <h2 className="text-sm font-semibold text-ink">
                    FHIR R4 Interoperability Activity
                  </h2>
                  <p className="text-xs text-mute">
                    Live resource counts from {fhirData?.server ?? "HAPI FHIR R4"}
                  </p>
                </div>
                <StatusBadge tone={fhirStatusTone}>{fhirData?.status ?? "Unavailable"}</StatusBadge>
              </div>

              <div className="p-5">
                <div className="mb-4 flex items-baseline justify-between">
                  <span className="text-xs font-medium text-mute">Total FHIR Resources</span>
                  <span className="text-2xl font-bold text-ink">
                    {fhirData?.total_resources.toLocaleString() ?? "—"}
                  </span>
                </div>

                <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                  {FHIR_RESOURCE_TYPES.map(({ key, label }) => {
                    const count = fhirData?.resource_counts[key] ?? null;
                    return (
                      <div
                        key={key}
                        className="rounded-xl border border-line bg-canvas/60 px-3 py-2.5"
                      >
                        <div className="text-xs text-mute">{label}</div>
                        <div className="mt-1 text-lg font-bold text-ink">
                          {count === null ? "—" : count.toLocaleString()}
                        </div>
                        <div className="text-[10px] text-mute">{key}</div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </section>

            <section className="panel lg:col-span-5">
              <div className="flex items-center justify-between border-b border-line px-5 py-4">
                <div>
                  <h2 className="text-sm font-semibold text-ink">PostgreSQL Clinical Records</h2>
                  <p className="text-xs text-mute">Normalized clinical entities stored locally</p>
                </div>
                <span className="text-xs font-semibold text-ink">
                  {summary.clinical_records.total.toLocaleString()} total
                </span>
              </div>
              <div className="grid grid-cols-2 gap-3 p-5 sm:grid-cols-3">
                {clinicalRows.map((row) => (
                  <div
                    key={row.label}
                    className="rounded-xl border border-line bg-canvas/60 px-3 py-2.5"
                  >
                    <div className="text-xs text-mute">{row.label}</div>
                    <div className="mt-1 text-lg font-bold text-ink">
                      {row.count.toLocaleString()}
                    </div>
                  </div>
                ))}
              </div>
            </section>
          </div>
        </>
      )}

      {/* 7. Recent Audit Activity & Infrastructure System Health */}
      <div className="grid gap-6 lg:grid-cols-12">
        {canViewAudit && (
          <section className="panel lg:col-span-7">
            <div className="flex items-center justify-between border-b border-line px-5 py-4">
              <div className="flex items-center gap-2.5">
                <div className="grid h-8 w-8 place-items-center rounded-lg bg-infobg text-action">
                  <Activity aria-hidden className="h-4 w-4" />
                </div>
                <div>
                  <h2 className="text-sm font-semibold text-ink">Recent Audit Activity</h2>
                  <p className="text-xs text-mute">Latest tamper-evident system events</p>
                </div>
              </div>
              <Link
                href="/audit"
                className="inline-flex items-center gap-1 text-xs font-semibold text-lnk hover:underline"
              >
                <span>View audit log</span>
                <ArrowRight aria-hidden className="h-3.5 w-3.5" />
              </Link>
            </div>

            <div className="p-5">
              {auditError ? (
                <ErrorState message={auditError} onRetry={() => void loadDashboard()} />
              ) : auditEvents.length === 0 ? (
                <EmptyState
                  title="No recent audit events"
                  hint="Audit entries will appear here as users interact with the platform."
                />
              ) : (
                <ul className="divide-y divide-line">
                  {auditEvents.map((ev) => (
                    <li
                      key={ev.id}
                      className="flex flex-wrap items-center justify-between gap-2 py-2.5 first:pt-0 last:pb-0"
                    >
                      <div className="min-w-0">
                        <div className="truncate text-sm font-medium text-ink">
                          {ev.action}
                          {ev.resource ? (
                            <span className="ml-1.5 font-normal text-mute">· {ev.resource}</span>
                          ) : null}
                        </div>
                        <div className="text-xs text-mute">
                          {ev.user} · {ev.timestamp}
                        </div>
                      </div>
                      <StatusBadge tone={ev.result === "Success" ? "ok" : "err"}>
                        {ev.result}
                      </StatusBadge>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </section>
        )}

        {canViewSystemHealth && (
          <section className={canViewAudit ? "panel lg:col-span-5" : "panel lg:col-span-12"}>
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line px-5 py-4">
              <div>
                <h2 className="text-sm font-semibold text-ink">System Health</h2>
                <p className="text-xs text-mute">Live Concord infrastructure status</p>
              </div>
              {healthLoading ? (
                <StatusBadge tone="info" spin>
                  Checking
                </StatusBadge>
              ) : systemHealth ? (
                <StatusBadge tone={systemStatusTone}>
                  {systemHealth.overall_status.toUpperCase()}
                </StatusBadge>
              ) : (
                <StatusBadge tone="err">Unavailable</StatusBadge>
              )}
            </div>

            <div className="p-5">
              {healthError ? (
                <p className="text-sm text-err">Unable to retrieve system health: {healthError}</p>
              ) : (
                <div className="space-y-3">
                  {systemServices.map((service) => {
                    const connected = service.value === service.expected;
                    return (
                      <div
                        key={service.name}
                        className="flex items-center justify-between rounded-xl border border-line bg-canvas/60 px-3.5 py-2.5"
                      >
                        <span className="text-sm font-medium text-ink">{service.name}</span>
                        {healthLoading ? (
                          <StatusBadge tone="info" spin>
                            Checking
                          </StatusBadge>
                        ) : systemHealth ? (
                          <StatusBadge tone={connected ? "ok" : "err"}>
                            {service.value?.toUpperCase() ?? "UNAVAILABLE"}
                          </StatusBadge>
                        ) : (
                          <StatusBadge tone="err">Unavailable</StatusBadge>
                        )}
                      </div>
                    );
                  })}
                  {systemHealth && (
                    <p className="pt-1 text-xs text-mute">
                      Last checked: {new Date(systemHealth.last_checked).toLocaleString()}
                    </p>
                  )}
                </div>
              )}
            </div>
          </section>
        )}
      </div>

      <p className="text-xs text-mute">
        Aggregated statistics only. No patient-identifiable information is displayed on the
        Overview dashboard.
      </p>
    </div>
  );
}
