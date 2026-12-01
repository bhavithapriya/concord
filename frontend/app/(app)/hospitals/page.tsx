"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { Building2, CheckCircle2, Plus, RefreshCw, Search, ShieldAlert } from "lucide-react";

import { PageHeader } from "@/components/layout/PageHeader";
import { EmptyState, ErrorState } from "@/components/ui/EmptyState";
import { HospitalCard } from "@/components/ui/HospitalCard";
import { LoadingSkeleton } from "@/components/ui/LoadingSkeleton";
import { Modal } from "@/components/ui/Modal";
import { StatCard } from "@/components/ui/StatCard";
import { StatusBadge } from "@/components/ui/StatusBadge";

import {
  listHospitals,
  registerHospital,
  updateHospital,
  type HospitalRecord,
} from "@/lib/api";
import { useStore } from "@/lib/store";

const STATUS_FILTERS = ["All", "Registered", "Connected", "Disconnected", "Error"] as const;

export default function HospitalsPage() {
  const { notify, user } = useStore();
  const canManage =
    user?.role === "Administrator" || user?.role === "Interoperability Operator";

  const [hospitals, setHospitals] = useState<HospitalRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("All");

  const [openAdd, setOpenAdd] = useState(false);
  const [name, setName] = useState("");
  const [sourceSystem, setSourceSystem] = useState("");
  const [endpointUrl, setEndpointUrl] = useState("");
  const [saving, setSaving] = useState(false);

  const [selected, setSelected] = useState<HospitalRecord | null>(null);
  const [editEndpoint, setEditEndpoint] = useState("");
  const [editStatus, setEditStatus] = useState<HospitalRecord["status"]>("Registered");

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setHospitals(await listHospitals());
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load hospitals");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    if (saving || !name.trim() || !sourceSystem.trim()) return;
    setSaving(true);
    setError(null);
    try {
      await registerHospital({
        name: name.trim(),
        source_system: sourceSystem.trim(),
        endpoint_url: endpointUrl.trim() || null,
        status: "Registered",
      });
      setOpenAdd(false);
      setName("");
      setSourceSystem("");
      setEndpointUrl("");
      notify("Hospital registered.");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to register hospital");
    } finally {
      setSaving(false);
    }
  };

  const handleStatusChange = async (h: HospitalRecord, status: HospitalRecord["status"]) => {
    if (saving) return;
    setSaving(true);
    setError(null);
    try {
      await updateHospital(h.id, { status });
      notify(`Updated ${h.name} status to ${status}.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update hospital");
    } finally {
      setSaving(false);
    }
  };

  const handleSaveEdit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selected || saving) return;
    setSaving(true);
    setError(null);
    try {
      await updateHospital(selected.id, {
        endpoint_url: editEndpoint.trim() || null,
        status: editStatus,
      });
      notify(`Updated ${selected.name}.`);
      setSelected(null);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update hospital");
    } finally {
      setSaving(false);
    }
  };

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return hospitals.filter((h) => {
      const matchesStatus = statusFilter === "All" || h.status === statusFilter;
      const matchesSearch =
        !q ||
        h.name.toLowerCase().includes(q) ||
        h.source_system.toLowerCase().includes(q) ||
        (h.endpoint_url ?? "").toLowerCase().includes(q);
      return matchesStatus && matchesSearch;
    });
  }, [hospitals, search, statusFilter]);

  const tone = (s: HospitalRecord["status"]) =>
    s === "Connected" ? "ok" : s === "Error" ? "err" : s === "Disconnected" ? "warn" : "info";

  const connectedCount = hospitals.filter((h) => h.status === "Connected").length;
  const attentionCount = hospitals.filter((h) => h.status !== "Connected").length;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Connected Hospitals"
        description="Manage partner healthcare systems, FHIR endpoints, and ingestion connectivity."
      >
        <button type="button" className="btn" disabled={loading} onClick={() => void load()}>
          <RefreshCw aria-hidden className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
          <span>{loading ? "Refreshing…" : "Refresh"}</span>
        </button>
        {canManage && (
          <button
            type="button"
            className="btn btn-primary"
            onClick={() => setOpenAdd(true)}
          >
            <Plus aria-hidden className="h-4 w-4" />
            <span>Register Hospital</span>
          </button>
        )}
      </PageHeader>

      {/* Hospital Overview */}
      <section aria-label="Hospital overview" className="grid gap-4 sm:grid-cols-3">
        <StatCard
          label="Registered Hospitals"
          value={hospitals.length}
          description="Total partner systems in registry"
          icon={Building2}
        />
        <StatCard
          label="Connected"
          value={connectedCount}
          description="Active FHIR / ingestion nodes"
          trend={connectedCount > 0 ? "Online" : "None"}
          trendTone={connectedCount > 0 ? "ok" : "warn"}
          icon={CheckCircle2}
        />
        <StatCard
          label="Registered / Inactive"
          value={attentionCount}
          description="Disconnected, registered, or error state"
          icon={ShieldAlert}
        />
      </section>

      {error && (
        <section className="panel">
          <ErrorState message={error} onRetry={() => void load()} />
        </section>
      )}

      {/* Search & Filter */}
      <section className="panel p-4">
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex min-w-[240px] flex-1 items-center gap-2 rounded-lg border border-line bg-canvas px-3 py-1.5 focus-within:border-action">
            <Search aria-hidden className="h-4 w-4 shrink-0 text-mute" />
            <input
              type="search"
              aria-label="Search hospitals"
              placeholder="Search by hospital name, source system, or endpoint..."
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              className="min-w-0 flex-1 bg-transparent text-sm text-ink placeholder:text-mute outline-none"
            />
          </div>

          <label className="flex items-center gap-1.5 text-xs font-medium text-mute">
            <span>Status</span>
            <select
              aria-label="Filter by hospital status"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="rounded-lg border border-line bg-surf px-2.5 py-1.5 text-xs font-medium text-ink"
            >
              {STATUS_FILTERS.map((s) => (
                <option key={s} value={s}>
                  {s}
                </option>
              ))}
            </select>
          </label>
        </div>

        <div className="mt-5">
          {loading ? (
            <LoadingSkeleton rows={4} />
          ) : filtered.length === 0 ? (
            <EmptyState
              title="No hospitals found"
              hint={
                hospitals.length
                  ? "Adjust your search or status filter."
                  : "Register a partner hospital to begin interoperability."
              }
              action={
                hospitals.length ? (
                  <button
                    type="button"
                    className="btn"
                    onClick={() => {
                      setSearch("");
                      setStatusFilter("All");
                    }}
                  >
                    Clear filters
                  </button>
                ) : undefined
              }
            />
          ) : (
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {filtered.map((h) => (
                <HospitalCard
                  key={h.id}
                  name={h.name}
                  code={h.source_system}
                  status={h.status}
                  statusTone={tone(h.status)}
                  patientCount={h.ingested_records_count}
                  lastSync={
                    h.last_successful_exchange
                      ? new Date(h.last_successful_exchange).toLocaleString()
                      : "Not synced"
                  }
                  action={
                    <div className="flex flex-wrap items-center gap-2">
                      <button
                        type="button"
                        className="btn px-2.5 py-1 text-xs"
                        onClick={() => {
                          setSelected(h);
                          setEditEndpoint(h.endpoint_url ?? "");
                          setEditStatus(h.status);
                        }}
                      >
                        Details
                      </button>
                      {canManage && h.status !== "Connected" && (
                        <button
                          type="button"
                          className="btn btn-primary px-2.5 py-1 text-xs"
                          disabled={saving}
                          onClick={() => void handleStatusChange(h, "Connected")}
                        >
                          Connect
                        </button>
                      )}
                      {canManage && h.status === "Connected" && (
                        <button
                          type="button"
                          className="btn px-2.5 py-1 text-xs"
                          disabled={saving}
                          onClick={() => void handleStatusChange(h, "Disconnected")}
                        >
                          Disconnect
                        </button>
                      )}
                    </div>
                  }
                />
              ))}
            </div>
          )}
        </div>
      </section>

      {/* Register Hospital Modal */}
      <Modal
        open={openAdd}
        title="Register Partner Hospital"
        onClose={() => setOpenAdd(false)}
      >
        <form className="space-y-3" onSubmit={(e) => void handleRegister(e)}>
          <label className="block text-xs font-semibold text-ink">
            Hospital Name
            <input
              required
              className="field"
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. City Care Hospital"
            />
          </label>
          <label className="block text-xs font-semibold text-ink">
            Source System Identifier
            <input
              required
              className="field"
              value={sourceSystem}
              onChange={(e) => setSourceSystem(e.target.value)}
              placeholder="e.g. Hospital C"
            />
          </label>
          <label className="block text-xs font-semibold text-ink">
            FHIR Endpoint URL (optional)
            <input
              type="url"
              className="field"
              value={endpointUrl}
              onChange={(e) => setEndpointUrl(e.target.value)}
              placeholder="https://fhir.hospital.org/r4"
            />
          </label>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" className="btn" onClick={() => setOpenAdd(false)}>
              Cancel
            </button>
            <button
              type="submit"
              className="btn btn-primary"
              disabled={saving || !name.trim() || !sourceSystem.trim()}
            >
              {saving ? "Registering…" : "Register"}
            </button>
          </div>
        </form>
      </Modal>

      {/* Hospital Details & Edit Modal */}
      <Modal
        open={selected !== null}
        title={selected ? selected.name : "Hospital Details"}
        onClose={() => setSelected(null)}
      >
        {selected && (
          <form className="space-y-4" onSubmit={(e) => void handleSaveEdit(e)}>
            <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-2 rounded-xl border border-line bg-canvas/50 p-3 text-xs">
              <dt className="text-mute">Hospital ID</dt>
              <dd className="break-all font-mono text-ink">{selected.id}</dd>
              <dt className="text-mute">Source System</dt>
              <dd className="font-semibold text-ink">{selected.source_system}</dd>
              <dt className="text-mute">Ingested Records</dt>
              <dd className="text-ink">{selected.ingested_records_count.toLocaleString()}</dd>
              <dt className="text-mute">Status</dt>
              <dd>
                <StatusBadge tone={tone(selected.status)}>{selected.status}</StatusBadge>
              </dd>
              <dt className="text-mute">Created</dt>
              <dd className="text-ink">{new Date(selected.created_at).toLocaleString()}</dd>
              <dt className="text-mute">Updated</dt>
              <dd className="text-ink">{new Date(selected.updated_at).toLocaleString()}</dd>
              {selected.last_error && (
                <>
                  <dt className="text-err">Last Error</dt>
                  <dd className="text-err">{selected.last_error}</dd>
                </>
              )}
            </dl>

            {canManage && (
              <>
                <label className="block text-xs font-semibold text-ink">
                  FHIR Endpoint URL
                  <input
                    type="url"
                    className="field"
                    value={editEndpoint}
                    onChange={(e) => setEditEndpoint(e.target.value)}
                    placeholder="https://fhir.hospital.org/r4"
                  />
                </label>
                <label className="block text-xs font-semibold text-ink">
                  Connection Status
                  <select
                    className="field"
                    value={editStatus}
                    onChange={(e) => setEditStatus(e.target.value as HospitalRecord["status"])}
                  >
                    {(["Registered", "Connected", "Disconnected", "Error"] as const).map((s) => (
                      <option key={s} value={s}>
                        {s}
                      </option>
                    ))}
                  </select>
                </label>
                <div className="flex justify-end gap-2 pt-2">
                  <button type="button" className="btn" onClick={() => setSelected(null)}>
                    Cancel
                  </button>
                  <button type="submit" className="btn btn-primary" disabled={saving}>
                    {saving ? "Saving…" : "Save Changes"}
                  </button>
                </div>
              </>
            )}
          </form>
        )}
      </Modal>
    </div>
  );
}
