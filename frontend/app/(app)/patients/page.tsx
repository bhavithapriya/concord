"use client";

import { Suspense, useCallback, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Eye, Filter, RefreshCw, Search, ShieldCheck, Users } from "lucide-react";

import { PageHeader } from "@/components/layout/PageHeader";
import { DataTable, type DataTableColumn } from "@/components/ui/DataTable";
import { EmptyState, ErrorState } from "@/components/ui/EmptyState";
import { LoadingSkeleton } from "@/components/ui/LoadingSkeleton";
import { Modal } from "@/components/ui/Modal";
import { StatCard } from "@/components/ui/StatCard";
import { StatusBadge } from "@/components/ui/StatusBadge";

import { api, isMock } from "@/lib/api";
import { useMask, useStore } from "@/lib/store";
import type { Patient, PatientResponse } from "@/lib/types";

const RESOLUTION_FILTERS = ["All", "Resolved", "Needs review", "Conflict", "Pending"] as const;
const GENDER_FILTERS = ["All", "female", "male", "other", "unknown"] as const;
const TONE = {
  Resolved: "ok",
  "Needs review": "warn",
  Conflict: "err",
  Pending: "info",
} as const;

const PAGE_SIZE = 8;

function PatientsContent() {
  const searchParams = useSearchParams();
  const initialQuery = searchParams.get("q") ?? "";
  const m = useMask();
  const { notify, user } = useStore();
  const canRevealPatient = user?.role !== "Auditor";

  const [rows, setRows] = useState<Patient[] | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [detailId, setDetailId] = useState<string | null>(null);
  const [detail, setDetail] = useState<PatientResponse | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);
  const [detailError, setDetailError] = useState<string | null>(null);
  const [revealReason, setRevealReason] = useState("Identity verification");
  const [revealBusy, setRevealBusy] = useState(false);

  const [q, setQ] = useState(initialQuery);
  const [hospitalFilter, setHospitalFilter] = useState("All");
  const [statusFilter, setStatusFilter] = useState<(typeof RESOLUTION_FILTERS)[number]>("All");
  const [genderFilter, setGenderFilter] = useState<(typeof GENDER_FILTERS)[number]>("All");
  const [page, setPage] = useState(0);
  const [sort, setSort] = useState<keyof Patient>("concordId");

  useEffect(() => {
    setQ(searchParams.get("q") ?? "");
    setPage(0);
  }, [searchParams]);

  const load = useCallback(() => {
    setErr(null);
    setRows(null);
    api
      .listPatients()
      .then(setRows)
      .catch((e: unknown) =>
        setErr(e instanceof Error ? e.message : "Unable to load patient records.")
      );
  }, []);

  useEffect(load, [load]);

  const hospitalOptions = useMemo(() => {
    const set = new Set<string>();
    for (const p of rows ?? []) {
      if (p.hospital) set.add(p.hospital);
    }
    return ["All", ...Array.from(set).sort()];
  }, [rows]);

  const view = useMemo(() => {
    const query = q.trim().toLowerCase();
    return (rows ?? [])
      .filter((p) => {
        if (statusFilter !== "All" && p.resolution !== statusFilter) return false;
        if (hospitalFilter !== "All" && p.hospital !== hospitalFilter) return false;
        if (genderFilter !== "All" && (p.gender ?? "").toLowerCase() !== genderFilter) {
          return false;
        }
        if (!query) return true;
        const idMatch = `${p.concordId} ${p.sourceId ?? ""} ${p.hospital ?? ""}`
          .toLowerCase()
          .includes(query);
        const nameMatch = m.revealed && p.name.toLowerCase().includes(query);
        return idMatch || nameMatch;
      })
      .sort((a, b) => String(a[sort] ?? "").localeCompare(String(b[sort] ?? "")));
  }, [rows, q, statusFilter, hospitalFilter, genderFilter, sort, m.revealed]);

  const pages = Math.max(1, Math.ceil(view.length / PAGE_SIZE));
  const cur = Math.min(page, pages - 1);
  const slice = view.slice(cur * PAGE_SIZE, cur * PAGE_SIZE + PAGE_SIZE);

  const openDetails = async (id: string) => {
    setDetailId(id);
    setDetail(null);
    setDetailError(null);
    setDetailLoading(true);
    try {
      setDetail(await api.getPatient(id));
    } catch (e) {
      setDetailError(e instanceof Error ? e.message : "Unable to load patient details.");
    } finally {
      setDetailLoading(false);
    }
  };

  const closeDetails = () => {
    setDetailId(null);
    setDetail(null);
    setDetailError(null);
  };

  const handlePatientReveal = async () => {
    if (!detailId || revealBusy) return;
    setRevealBusy(true);
    try {
      await api.revealPatientData(revealReason.trim() || "Identity verification", 300, detailId);
      setDetail(await api.getPatient(detailId));
      notify("Temporary patient reveal granted and logged.");
    } catch (e) {
      setDetailError(e instanceof Error ? e.message : "Unable to reveal patient details.");
    } finally {
      setRevealBusy(false);
    }
  };

  const handlePatientHide = async () => {
    if (!detailId || revealBusy) return;
    setRevealBusy(true);
    try {
      await api.hidePatientData(detailId);
      setDetail(await api.getPatient(detailId));
      notify("Patient details masked.");
    } catch (e) {
      setDetailError(e instanceof Error ? e.message : "Unable to hide patient details.");
    } finally {
      setRevealBusy(false);
    }
  };

  const clearFilters = () => {
    setQ("");
    setHospitalFilter("All");
    setStatusFilter("All");
    setGenderFilter("All");
    setPage(0);
  };

  const columns: DataTableColumn<Patient>[] = [
    {
      key: "concordId",
      header: "Concord ID",
      render: (p) => (
        <span className="font-mono text-xs font-semibold text-ink">{p.concordId}</span>
      ),
    },
    {
      key: "sourceId",
      header: "Source ID",
      render: (p) => <span className="text-xs text-mute">{p.sourceId ?? "—"}</span>,
    },
    {
      key: "name",
      header: "Patient Name",
      render: (p) => <span className="font-medium text-ink">{m.name(p.name)}</span>,
    },
    {
      key: "dob",
      header: "Date of Birth",
      render: (p) => <span className="text-ink">{m.dob(p.dob)}</span>,
    },
    {
      key: "gender",
      header: "Gender",
      render: (p) => <span className="capitalize text-ink">{p.gender || "—"}</span>,
    },
    {
      key: "hospital",
      header: "Source Hospital",
      render: (p) => <span className="text-ink">{p.hospital ?? "—"}</span>,
    },
    {
      key: "resolution",
      header: "Matching Status",
      render: (p) =>
        p.resolution ? (
          <StatusBadge tone={TONE[p.resolution]}>{p.resolution}</StatusBadge>
        ) : (
          <span className="text-xs text-mute">—</span>
        ),
    },
    {
      key: "actions",
      header: "Details",
      align: "right",
      render: (p) => (
        <button
          type="button"
          className="btn px-2.5 py-1 text-xs"
          disabled={isMock}
          onClick={(e) => {
            e.stopPropagation();
            void openDetails(p.concordId);
          }}
        >
          <Eye aria-hidden className="h-3.5 w-3.5" />
          <span>{isMock ? "Unavailable" : "View"}</span>
        </button>
      ),
    },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Patients"
        description="Unified master patient index across connected healthcare systems."
      >
        <StatusBadge tone={m.revealed ? "warn" : "ok"}>
          <ShieldCheck aria-hidden className="h-3.5 w-3.5" />
          {m.revealed ? "PII Revealed (Logged)" : "PII Masked"}
        </StatusBadge>
        <button type="button" onClick={load} disabled={!rows && !err} className="btn">
          <RefreshCw aria-hidden className={`h-4 w-4 ${!rows && !err ? "animate-spin" : ""}`} />
          <span>Refresh</span>
        </button>
      </PageHeader>

      {/* Summary KPIs */}
      <section aria-label="Patient summary" className="grid gap-4 sm:grid-cols-3">
        <StatCard
          label="Total Patients"
          value={rows ? rows.length : "—"}
          description="Loaded from Concord PostgreSQL"
          icon={Users}
        />
        <StatCard
          label="Matching Filter"
          value={rows ? view.length : "—"}
          description="Patients matching active search & filters"
          icon={Filter}
        />
        <StatCard
          label="Page"
          value={rows ? `${cur + 1} / ${pages}` : "—"}
          description={`${PAGE_SIZE} records per page`}
          icon={Search}
        />
      </section>

      {/* Search & Filters + Table */}
      <section className="panel overflow-hidden">
        <div className="flex flex-wrap items-center gap-3 border-b border-line bg-canvas/40 p-4">
          <div className="flex min-w-[240px] flex-1 items-center gap-2 rounded-lg border border-line bg-surf px-3 py-1.5 focus-within:border-action">
            <Search aria-hidden className="h-4 w-4 shrink-0 text-mute" />
            <input
              type="search"
              aria-label="Search patients"
              placeholder={
                m.revealed
                  ? "Search by patient name, Concord ID, or Source ID..."
                  : "Search by Concord ID or Source ID (names masked)..."
              }
              className="min-w-0 flex-1 bg-transparent text-sm text-ink placeholder:text-mute outline-none"
              value={q}
              onChange={(e) => {
                setQ(e.target.value);
                setPage(0);
              }}
            />
          </div>

          <label className="flex items-center gap-1.5 text-xs font-medium text-mute">
            <span>Hospital</span>
            <select
              aria-label="Filter by hospital"
              className="rounded-lg border border-line bg-surf px-2.5 py-1.5 text-xs font-medium text-ink"
              value={hospitalFilter}
              onChange={(e) => {
                setHospitalFilter(e.target.value);
                setPage(0);
              }}
            >
              {hospitalOptions.map((h) => (
                <option key={h} value={h}>
                  {h}
                </option>
              ))}
            </select>
          </label>

          <label className="flex items-center gap-1.5 text-xs font-medium text-mute">
            <span>Status</span>
            <select
              aria-label="Filter by resolution status"
              className="rounded-lg border border-line bg-surf px-2.5 py-1.5 text-xs font-medium text-ink"
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value as (typeof RESOLUTION_FILTERS)[number]);
                setPage(0);
              }}
            >
              {RESOLUTION_FILTERS.map((x) => (
                <option key={x} value={x}>
                  {x}
                </option>
              ))}
            </select>
          </label>

          <label className="flex items-center gap-1.5 text-xs font-medium text-mute">
            <span>Gender</span>
            <select
              aria-label="Filter by gender"
              className="rounded-lg border border-line bg-surf px-2.5 py-1.5 text-xs font-medium capitalize text-ink"
              value={genderFilter}
              onChange={(e) => {
                setGenderFilter(e.target.value as (typeof GENDER_FILTERS)[number]);
                setPage(0);
              }}
            >
              {GENDER_FILTERS.map((g) => (
                <option key={g} value={g}>
                  {g}
                </option>
              ))}
            </select>
          </label>

          <label className="flex items-center gap-1.5 text-xs font-medium text-mute">
            <span>Sort</span>
            <select
              aria-label="Sort patients by"
              className="rounded-lg border border-line bg-surf px-2.5 py-1.5 text-xs font-medium text-ink"
              value={sort}
              onChange={(e) => setSort(e.target.value as keyof Patient)}
            >
              <option value="concordId">Concord ID</option>
              <option value="name">Name</option>
              <option value="dob">Date of Birth</option>
              <option value="hospital">Hospital</option>
            </select>
          </label>
        </div>

        {err ? (
          <ErrorState message={err} onRetry={load} />
        ) : !rows ? (
          <LoadingSkeleton rows={6} />
        ) : slice.length === 0 ? (
          <EmptyState
            title="No patient records found"
            hint="Adjust your search query or clear the active filters."
            action={
              <button type="button" className="btn" onClick={clearFilters}>
                Clear filters
              </button>
            }
          />
        ) : (
          <>
            <DataTable
              columns={columns}
              rows={slice}
              rowKey={(p) => p.concordId}
              onRowClick={isMock ? undefined : (p) => void openDetails(p.concordId)}
              className="rounded-none border-0"
            />
            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-line bg-canvas/30 px-4 py-3 text-xs text-mute">
              <span>
                Showing <strong>{cur * PAGE_SIZE + 1}</strong>–
                <strong>{cur * PAGE_SIZE + slice.length}</strong> of{" "}
                <strong>{view.length}</strong> patients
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

      <Modal open={detailId !== null} title="Patient Details" onClose={closeDetails}>
        {detailLoading ? (
          <LoadingSkeleton rows={4} />
        ) : detailError ? (
          <ErrorState
            message={detailError}
            onRetry={() => detailId && void openDetails(detailId)}
          />
        ) : (
          detail && (
            <>
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-line bg-canvas p-3 text-xs">
                <span className="font-medium text-ink">
                  {detail.is_masked
                    ? "Server-masked PII"
                    : "Temporarily unmasked (audit logged)"}
                </span>
                {detail.is_masked && canRevealPatient ? (
                  <div className="flex items-center gap-2">
                    <input
                      className="rounded-lg border border-line bg-surf px-2.5 py-1 text-xs text-ink"
                      aria-label="Reveal reason"
                      value={revealReason}
                      onChange={(e) => setRevealReason(e.target.value)}
                    />
                    <button
                      type="button"
                      className="btn btn-primary px-2.5 py-1 text-xs"
                      disabled={revealBusy}
                      onClick={() => void handlePatientReveal()}
                    >
                      {revealBusy ? "Revealing…" : "Reveal"}
                    </button>
                  </div>
                ) : !detail.is_masked && canRevealPatient ? (
                  <button
                    type="button"
                    className="btn px-2.5 py-1 text-xs"
                    disabled={revealBusy}
                    onClick={() => void handlePatientHide()}
                  >
                    {revealBusy ? "Masking…" : "Mask now"}
                  </button>
                ) : (
                  <span className="text-mute">Masked &amp; read-only ({user?.role})</span>
                )}
              </div>

              <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-2.5 text-sm">
                <dt className="text-mute">Concord Patient ID</dt>
                <dd className="break-all font-mono text-xs font-semibold text-ink">
                  {detail.concord_patient_id}
                </dd>

                <dt className="text-mute">Name</dt>
                <dd className="font-medium text-ink">
                  {detail.is_masked
                    ? [detail.first_name, detail.middle_name, detail.last_name]
                        .filter(Boolean)
                        .join(" ")
                    : m.name(
                        [detail.first_name, detail.middle_name, detail.last_name]
                          .filter(Boolean)
                          .join(" ")
                      )}
                </dd>

                <dt className="text-mute">Date of Birth</dt>
                <dd className="text-ink">
                  {detail.is_masked ? detail.date_of_birth : m.dob(detail.date_of_birth)}
                </dd>

                <dt className="text-mute">Gender</dt>
                <dd className="capitalize text-ink">{detail.gender || "Not provided"}</dd>

                <dt className="text-mute">Phone</dt>
                <dd className="text-ink">{detail.phone ?? "Not provided"}</dd>

                <dt className="text-mute">Address</dt>
                <dd className="text-ink">{detail.address ?? "Not provided"}</dd>
              </dl>
            </>
          )
        )}
      </Modal>
    </div>
  );
}

export default function PatientsPage() {
  return (
    <Suspense fallback={<LoadingSkeleton rows={6} />}>
      <PatientsContent />
    </Suspense>
  );
}
