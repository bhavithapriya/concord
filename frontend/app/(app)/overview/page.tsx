
"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";

import { PageHeader } from "@/components/layout/PageHeader";
import { Skeleton } from "@/components/ui/Skeleton";
import { ErrorState } from "@/components/ui/EmptyState";
import { Status } from "@/components/ui/Status";

import { api } from "@/lib/api";
import type { DashboardSummary, SystemHealth } from "@/lib/api";
import { canAccessRoute } from "@/lib/rbac";
import { useStore } from "@/lib/store";

const fhirResourceLabels: Record<string, string> = {
  Patient: "Patients",
  Encounter: "Encounters",
  Condition: "Conditions",
  Observation: "Observations",
  Medication: "Medications",
  Procedure: "Procedures",
  AllergyIntolerance: "Allergy Intolerances",
};

const fhirResourceTypes = [
  "Patient",
  "Encounter",
  "Condition",
  "Observation",
  "Medication",
  "Procedure",
  "AllergyIntolerance",
];

export default function OverviewPage() {
  const { user } = useStore();
  const [summary, setSummary] = useState<DashboardSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [systemHealth, setSystemHealth] =
    useState<SystemHealth | null>(null);

  const [healthLoading, setHealthLoading] = useState(true);
  const [healthError, setHealthError] = useState<string | null>(null);

  // =====================================================
  // LOAD DASHBOARD AND SYSTEM HEALTH
  // =====================================================

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setHealthLoading(true);

    setError(null);
    setHealthError(null);

    const [dashboardResult, healthResult] =
      await Promise.allSettled([
        api.getDashboardSummary(),
        api.getSystemHealth(),
      ]);

    // Dashboard statistics

    if (dashboardResult.status === "fulfilled") {
      setSummary(dashboardResult.value);
    } else {
      setError(
        dashboardResult.reason instanceof Error
          ? dashboardResult.reason.message
          : "Unable to load dashboard statistics."
      );
    }

    // System health

    if (healthResult.status === "fulfilled") {
      setSystemHealth(healthResult.value);
    } else {
      setHealthError(
        healthResult.reason instanceof Error
          ? healthResult.reason.message
          : "Unable to retrieve system health."
      );
    }

    setLoading(false);
    setHealthLoading(false);
  }, []);

  useEffect(() => {
    void loadDashboard();
  }, [loadDashboard]);

  // =====================================================
  // DASHBOARD DATA
  // =====================================================

  const kpis = [
    {
      label: "Total patients",
      value: summary?.patients.total ?? 0,
      description: "Registered Concord patients",
      href: "/patients",
    },
    {
      label: "Source records",
      value: summary?.sources.total ?? 0,
      description: "Across connected hospitals",
      href: "/resolution",
    },
    {
      label: "Pending reviews",
      value: summary?.reviews.pending ?? 0,
      description: "Awaiting human review",
      href: "/review",
    },
    {
      label: "Clinical records",
      value: summary?.clinical_records.total ?? 0,
      description: "Stored PostgreSQL clinical records",
      href: "/fhir/transformation",
    },
  ];

  const hospitalData = Object.entries(
    summary?.sources.by_hospital ?? {}
  );

  const matchingData = Object.entries(
    summary?.matching.by_decision ?? {}
  );

  const clinicalData = [
    ["Encounters", summary?.clinical_records.encounters ?? 0],
    ["Conditions", summary?.clinical_records.conditions ?? 0],
    ["Medications", summary?.clinical_records.medications ?? 0],
    ["Observations", summary?.clinical_records.observations ?? 0],
    ["Procedures", summary?.clinical_records.procedures ?? 0],
    ["Allergies", summary?.clinical_records.allergies ?? 0],
  ] as const;

  // =====================================================
  // FHIR STATUS
  // =====================================================

  const fhirData = summary?.fhir;

  const fhirStatusTone =
    fhirData?.status === "connected"
      ? "ok"
      : fhirData?.status === "partial"
        ? "warn"
        : "err";

  // =====================================================
  // SYSTEM HEALTH STATUS
  // =====================================================

  const systemStatusTone =
    systemHealth?.overall_status === "healthy"
      ? "ok"
      : systemHealth?.overall_status === "degraded"
        ? "warn"
        : "err";

  const systemServices = [
    {
      name: "FastAPI Backend",
      value: systemHealth?.services.backend,
      expected: "healthy",
    },
    {
      name: "PostgreSQL Database",
      value: systemHealth?.services.database,
      expected: "connected",
    },
    {
      name: "HAPI FHIR R4",
      value: systemHealth?.services.hapi_fhir,
      expected: "connected",
    },
  ];

  // =====================================================
  // RENDER
  // =====================================================

  return (
    <>
      <PageHeader
        title="Overview"
        description="Healthcare interoperability activity across connected hospitals."
      />

      {/* =================================================
          DASHBOARD ERROR
      ================================================= */}

      {error && (
        <section className="panel mb-4">
          <ErrorState
            message={error}
            onRetry={loadDashboard}
          />
        </section>
      )}

      {/* =================================================
          DASHBOARD KPI CARDS
      ================================================= */}

      <dl className="panel animate-fade-in mb-4 grid grid-cols-2 lg:grid-cols-4">
        {kpis.map((kpi) => {
          const allowed = canAccessRoute(user?.role, kpi.href);
          const content = (
            <>
              <dt className="text-xs text-mute">
                {kpi.label}
              </dt>

              <dd className="text-2xl font-semibold">
                {loading ? (
                  <span className="text-mute">...</span>
                ) : (
                  kpi.value.toLocaleString("en-IN")
                )}
              </dd>

              <div className="text-xs text-mute">
                {kpi.description}
              </div>
            </>
          );
          return allowed ? (
            <Link
              key={kpi.label}
              href={kpi.href}
              className="block border-b border-r border-line p-4 transition-colors duration-150 last:border-r-0 hover:bg-canvas lg:border-b-0"
            >
              {content}
            </Link>
          ) : (
            <div
              key={kpi.label}
              className="border-b border-r border-line p-4 last:border-r-0 lg:border-b-0"
            >
              {content}
            </div>
          );
        })}
      </dl>

      {/* =================================================
          DASHBOARD LOADING
      ================================================= */}

      {!summary && loading && (
        <section className="panel mb-4 p-4">
          <Skeleton rows={5} />
        </section>
      )}

      {summary && (
        <>
          {/* =================================================
              HOSPITAL NETWORK AND MATCHING STATISTICS
          ================================================= */}

          <div className="mb-4 grid gap-4 lg:grid-cols-2">

            {/* Hospital distribution */}

            <section className="panel">
              <div className="flex items-center justify-between border-b border-line p-3.5">
                <h2 className="font-semibold">
                  Connected hospital records
                </h2>

                <Status tone="ok">
                  Live data
                </Status>
              </div>

              <div className="space-y-4 p-4">
                {hospitalData.length === 0 ? (
                  <p className="text-sm text-mute">
                    No hospital source records available.
                  </p>
                ) : (
                  hospitalData.map(([hospital, count]) => {
                    const percentage =
                      summary.sources.total > 0
                        ? (count / summary.sources.total) * 100
                        : 0;

                    return (
                      <div key={hospital}>
                        <div className="mb-2 flex justify-between text-sm">
                          <span>{hospital}</span>

                          <span className="font-semibold">
                            {count.toLocaleString("en-IN")}
                          </span>
                        </div>

                        <div className="h-2 overflow-hidden rounded-full bg-line">
                          <div
                            className="h-full rounded-full bg-accent transition-[width] duration-500 ease-out"
                            style={{
                              width: `${percentage}%`,
                            }}
                          />
                        </div>

                        <p className="mt-1 text-xs text-mute">
                          {percentage.toFixed(1)}% of source records
                        </p>
                      </div>
                    );
                  })
                )}

                <div className="border-t border-line pt-3 text-sm">
                  <div className="flex justify-between">
                    <span className="text-mute">
                      Total source records
                    </span>

                    <strong>
                      {summary.sources.total.toLocaleString("en-IN")}
                    </strong>
                  </div>
                </div>
              </div>
            </section>

            {/* Matching statistics */}

            <section className="panel">
              <div className="border-b border-line p-3.5">
                <h2 className="font-semibold">
                  Matching statistics
                </h2>

                <p className="mt-1 text-xs text-mute">
                  Current stored decisions, including any human-reviewed
                  decisions.
                </p>
              </div>

              <div className="p-4">
                <div className="mb-4">
                  <p className="text-xs text-mute">
                    Total matching results
                  </p>

                  <p className="text-3xl font-semibold">
                    {summary.matching.total.toLocaleString("en-IN")}
                  </p>
                </div>

                {matchingData.length === 0 ? (
                  <p className="text-sm text-mute">
                    No matching results recorded yet.
                  </p>
                ) : (
                  <div className="space-y-3">
                    {matchingData.map(([decision, count]) => (
                      <div
                        key={decision}
                        className="flex items-center justify-between border-b border-line pb-2"
                      >
                        <span className="text-sm">
                          {decision.replaceAll("_", " ")}
                        </span>

                        <span className="font-semibold">
                          {count}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </section>
          </div>

          {/* =================================================
              HUMAN REVIEW STATISTICS
          ================================================= */}

          <section className="panel mb-4">
            <div className="border-b border-line p-3.5">
              <h2 className="font-semibold">
                Human review statistics
              </h2>
            </div>

            <div className="grid grid-cols-2 lg:grid-cols-4">
              {[
                ["Pending reviews", summary.reviews.pending],
                ["Completed reviews", summary.reviews.completed],
                ["Human-confirmed matches", summary.reviews.human_match],
                [
                  "Human-confirmed non-matches",
                  summary.reviews.human_no_match,
                ],
              ].map(([label, value]) => (
                <div
                  key={label}
                  className="border-b border-r border-line p-4"
                >
                  <p className="text-xs text-mute">
                    {label}
                  </p>

                  <p className="mt-1 text-2xl font-semibold">
                    {Number(value).toLocaleString("en-IN")}
                  </p>
                </div>
              ))}
            </div>
          </section>

          {/* =================================================
              POSTGRESQL CLINICAL RECORDS
          ================================================= */}

          <section className="panel mb-4">
            <div className="flex items-center justify-between border-b border-line p-3.5">
              <h2 className="font-semibold">
                Clinical data distribution
              </h2>

              <span className="text-xs text-mute">
                {summary.clinical_records.total.toLocaleString("en-IN")} total
                records
              </span>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6">
              {clinicalData.map(([label, count]) => (
                <div
                  key={label}
                  className="border-b border-r border-line p-4"
                >
                  <p className="text-xs text-mute">
                    {label}
                  </p>

                  <p className="mt-1 text-xl font-semibold">
                    {count.toLocaleString("en-IN")}
                  </p>
                </div>
              ))}
            </div>

            <p className="px-4 py-3 text-xs text-mute">
              Source: Concord PostgreSQL database.
            </p>
          </section>

          {/* =================================================
              HAPI FHIR R4 RESOURCES
          ================================================= */}

          <section className="panel mb-4">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line p-3.5">
              <div>
                <h2 className="font-semibold">
                  HAPI FHIR R4 Resources
                </h2>

                <p className="mt-1 text-xs text-mute">
                  Live resource counts retrieved from the HAPI FHIR server.
                </p>
              </div>

              <Status tone={fhirStatusTone}>
                {fhirData?.status ?? "Unavailable"}
              </Status>
            </div>

            <div className="border-b border-line p-4">
              <p className="text-xs text-mute">
                Total FHIR resources
              </p>

              <p className="mt-1 text-3xl font-semibold">
                {fhirData?.total_resources.toLocaleString("en-IN") ?? "—"}
              </p>

              <p className="mt-1 text-xs text-mute">
                Server: {fhirData?.server ?? "HAPI FHIR R4"}
              </p>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4">
              {fhirResourceTypes.map((resourceType) => {
                const count =
                  fhirData?.resource_counts[resourceType] ?? null;

                return (
                  <div
                    key={resourceType}
                    className="border-b border-r border-line p-4"
                  >
                    <p className="text-xs text-mute">
                      {fhirResourceLabels[resourceType]}
                    </p>

                    <p className="mt-1 text-xl font-semibold">
                      {count === null
                        ? "Unavailable"
                        : count.toLocaleString("en-IN")}
                    </p>

                    <p className="mt-1 text-xs text-mute">
                      {resourceType}
                    </p>
                  </div>
                );
              })}
            </div>

            {fhirData &&
              Object.keys(fhirData.errors).length > 0 && (
                <div className="border-t border-line p-4">
                  <p className="text-sm font-medium">
                    Some FHIR resource counts could not be retrieved.
                  </p>

                  <p className="mt-1 text-xs text-mute">
                    The server is partially available. Check the backend
                    logs for individual resource errors.
                  </p>
                </div>
              )}

            <div className="border-t border-line px-4 py-3">
              <p className="text-xs text-mute">
                Source: HAPI FHIR R4 server. These counts are independent
                of the PostgreSQL clinical-record statistics above.
              </p>
            </div>
          </section>

          {/* =================================================
              FEEDBACK STATISTICS
          ================================================= */}

          <section className="panel mb-4">
            <div className="p-4">
              <p className="text-xs text-mute">
                Feedback records submitted
              </p>

              <p className="mt-1 text-2xl font-semibold">
                {summary.feedback.total.toLocaleString("en-IN")}
              </p>
            </div>
          </section>
        </>
      )}

      {/* =================================================
          SYSTEM HEALTH MONITORING
      ================================================= */}

      <section className="panel mb-4">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line p-4">
          <div>
            <h2 className="font-semibold">
              System Health
            </h2>

            <p className="mt-1 text-xs text-mute">
              Live connectivity status of Concord infrastructure.
            </p>
          </div>

          {healthLoading ? (
            <Status tone="info">
              Checking...
            </Status>
          ) : systemHealth ? (
            <Status tone={systemStatusTone}>
              {systemHealth.overall_status.toUpperCase()}
            </Status>
          ) : (
            <Status tone="err">
              Unavailable
            </Status>
          )}
        </div>

        {healthError ? (
          <div className="p-4">
            <p className="text-sm text-mute">
              Unable to retrieve system health: {healthError}
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-3">
            {systemServices.map((service) => {
              const connected =
                service.value === service.expected;

              return (
                <div
                  key={service.name}
                  className="border-b border-r border-line p-4"
                >
                  <p className="text-sm font-medium">
                    {service.name}
                  </p>

                  <div className="mt-2">
                    {healthLoading ? (
                      <Status tone="info">
                        Checking...
                      </Status>
                    ) : systemHealth ? (
                      <Status tone={connected ? "ok" : "err"}>
                        {service.value?.toUpperCase() ?? "UNAVAILABLE"}
                      </Status>
                    ) : (
                      <Status tone="err">
                        Unavailable
                      </Status>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        )}

        {systemHealth && (
          <div className="border-t border-line px-4 py-3">
            <p className="text-xs text-mute">
              Last checked:{" "}
              {new Date(systemHealth.last_checked).toLocaleString("en-IN")}
            </p>
          </div>
        )}
      </section>

      {/* =================================================
          DASHBOARD FOOTER AND REFRESH
      ================================================= */}

      <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
        <p className="text-xs text-mute">
          Aggregated statistics only. No patient-identifiable information
          is displayed.
        </p>

        <button
          onClick={loadDashboard}
          disabled={loading || healthLoading}
          className="btn"
        >
          {loading || healthLoading
            ? "Refreshing..."
            : "Refresh dashboard"}
        </button>
      </div>
    </>
  );
}
