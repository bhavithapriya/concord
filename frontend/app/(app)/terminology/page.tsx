"use client";
import { useCallback, useEffect, useState } from "react";
import clsx from "clsx";
import { PageHeader } from "@/components/layout/PageHeader";
import { Modal } from "@/components/ui/Modal";
import { Status } from "@/components/ui/Status";
import {
  createTerminologyMapping,
  getTerminologyMappingHistory,
  listTerminologyMappings,
  listUnmappedTerminologyCodes,
  updateTerminologyMapping,
  validateTerminologyMapping,
  type TerminologyMappingHistoryRecord,
  type TerminologyMappingRecord,
  type UnmappedCodeRecord,
} from "@/lib/api";

const STATUS_FILTERS = ["All", "pending", "approved", "corrected", "rejected", "unmapped"];
const DOMAINS = ["All", "Condition", "Lab", "Medication", "Procedure", "Allergy", "VitalSign"];
const TARGET_SYSTEMS = ["SNOMED CT", "LOINC", "ICD-10", "RxNorm", "UCUM"];

type DialogState =
  | { kind: "create"; prefill?: UnmappedCodeRecord }
  | { kind: "edit"; mapping: TerminologyMappingRecord }
  | { kind: "reject"; mapping: TerminologyMappingRecord }
  | null;

export default function TerminologyPage() {
  const [mappings, setMappings] = useState<TerminologyMappingRecord[]>([]);
  const [unmapped, setUnmapped] = useState<UnmappedCodeRecord[]>([]);
  const [history, setHistory] = useState<TerminologyMappingHistoryRecord[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [domain, setDomain] = useState("All");
  const [statusFilter, setStatusFilter] = useState("All");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const [dlg, setDlg] = useState<DialogState>(null);
  const [sourceSystem, setSourceSystem] = useState("Hospital A");
  const [sourceCode, setSourceCode] = useState("");
  const [sourceDisplay, setSourceDisplay] = useState("");
  const [formDomain, setFormDomain] = useState("Condition");
  const [targetSystem, setTargetSystem] = useState(TARGET_SYSTEMS[0]);
  const [targetCode, setTargetCode] = useState("");
  const [targetDisplay, setTargetDisplay] = useState("");
  const [note, setNote] = useState("");

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [mList, uList] = await Promise.all([
        listTerminologyMappings({ domain, mapping_status: statusFilter, search }),
        listUnmappedTerminologyCodes(),
      ]);
      setMappings(mList);
      setUnmapped(uList);
      if (mList.length > 0 && !mList.some((m) => m.id === selectedId)) {
        setSelectedId(mList[0].id);
      } else if (mList.length === 0) {
        setSelectedId(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load terminology data");
    } finally {
      setLoading(false);
    }
  }, [domain, statusFilter, search, selectedId]);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  useEffect(() => {
    if (!selectedId) {
      setHistory([]);
      return;
    }
    getTerminologyMappingHistory(selectedId)
      .then(setHistory)
      .catch(() => setHistory([]));
  }, [selectedId]);

  const selected = mappings.find((m) => m.id === selectedId) ?? null;

  const openCreate = (prefill?: UnmappedCodeRecord) => {
    setSourceSystem(prefill?.source_system ?? "Hospital A");
    setSourceCode(prefill?.source_code ?? "");
    setSourceDisplay(prefill?.source_display ?? "");
    setFormDomain(prefill?.domain ?? "Condition");
    setTargetSystem(TARGET_SYSTEMS[0]);
    setTargetCode("");
    setTargetDisplay("");
    setNote("");
    setDlg({ kind: "create", prefill });
  };

  const openEdit = (mapping: TerminologyMappingRecord) => {
    setTargetSystem(mapping.target_system ?? TARGET_SYSTEMS[0]);
    setTargetCode(mapping.target_code ?? "");
    setTargetDisplay(mapping.target_display ?? "");
    setNote("");
    setDlg({ kind: "edit", mapping });
  };

  const openReject = (mapping: TerminologyMappingRecord) => {
    setNote("");
    setDlg({ kind: "reject", mapping });
  };

  const handleConfirm = async () => {
    if (!dlg) return;
    setSaving(true);
    setError(null);
    try {
      if (dlg.kind === "create") {
        const created = await createTerminologyMapping({
          source_system: sourceSystem.trim(),
          source_code: sourceCode.trim(),
          source_display: sourceDisplay.trim() || null,
          domain: formDomain,
          target_system: targetCode.trim() ? targetSystem : null,
          target_code: targetCode.trim() || null,
          target_display: targetDisplay.trim() || null,
          mapping_status: targetCode.trim() ? "pending" : "unmapped",
          notes: note.trim() || null,
        });
        setSelectedId(created.id);
      } else if (dlg.kind === "edit") {
        await updateTerminologyMapping(dlg.mapping.id, {
          target_system: targetSystem,
          target_code: targetCode.trim() || null,
          target_display: targetDisplay.trim() || null,
          mapping_status: "corrected",
          notes: note.trim() || null,
        });
      } else if (dlg.kind === "reject") {
        await updateTerminologyMapping(dlg.mapping.id, {
          mapping_status: "rejected",
          notes: note.trim() || null,
        });
      }
      setDlg(null);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save mapping");
    } finally {
      setSaving(false);
    }
  };

  const handleApprove = async (mapping: TerminologyMappingRecord) => {
    setSaving(true);
    setError(null);
    try {
      await updateTerminologyMapping(mapping.id, { mapping_status: "approved" });
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to approve mapping");
    } finally {
      setSaving(false);
    }
  };

  const handleValidate = async (mapping: TerminologyMappingRecord) => {
    setSaving(true);
    setError(null);
    try {
      await validateTerminologyMapping(mapping.id);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to validate mapping");
    } finally {
      setSaving(false);
    }
  };

  const validationTone = (v: string) =>
    v === "validated" ? "ok" : v === "rejected" ? "err" : "warn";

  return (
    <>
      <PageHeader
        title="Terminology Mapping"
        description="Map hospital local codes to standard clinical terminologies (SNOMED CT, LOINC, ICD-10, RxNorm, UCUM) with persistent audit history."
      />

      {error && (
        <div role="alert" className="mb-4 rounded border border-line bg-errbg p-3 text-sm text-err">
          {error}
        </div>
      )}

      <section className="panel">
        <div className="flex flex-wrap items-center gap-3 border-b border-line p-3 text-xs text-mute">
          <label>
            Domain{" "}
            <select
              className="ml-1 rounded border border-line bg-surf px-2 py-1 text-sm text-ink"
              value={domain}
              onChange={(e) => setDomain(e.target.value)}
            >
              {DOMAINS.map((d) => (
                <option key={d}>{d}</option>
              ))}
            </select>
          </label>
          <label>
            Status{" "}
            <select
              className="ml-1 rounded border border-line bg-surf px-2 py-1 text-sm text-ink"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            >
              {STATUS_FILTERS.map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </label>
          <input
            type="search"
            placeholder="Search code or display..."
            className="rounded border border-line bg-surf px-2.5 py-1 text-sm text-ink"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <span className="flex-1" />
          <button className="btn btn-primary" onClick={() => openCreate()}>
            New mapping
          </button>
        </div>

        {loading ? (
          <div className="p-8 text-center text-sm text-mute">Loading terminology mappings...</div>
        ) : mappings.length === 0 ? (
          <div className="p-8 text-center">
            <h3 className="font-semibold">No terminology mappings found.</h3>
            <p className="mt-1 text-xs text-mute">Create a mapping or select an unmapped code below.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-[13px]">
              <thead>
                <tr>
                  {["Source", "Domain", "Local Code", "Target Mapping", "Validation", "Status", ""].map((h) => (
                    <th key={h} scope="col" className="th">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {mappings.map((m) => (
                  <tr key={m.id} className={clsx(m.id === selectedId && "bg-infobg")}>
                    <td className="td">{m.source_system}</td>
                    <td className="td">{m.domain}</td>
                    <td className="td">
                      {m.source_code}
                      {m.source_display && <div className="text-xs text-mute">{m.source_display}</div>}
                    </td>
                    <td className="td">
                      {m.target_code ? (
                        <>
                          {m.target_system} {m.target_code}
                          {m.target_display && <div className="text-xs text-mute">{m.target_display}</div>}
                        </>
                      ) : (
                        <span className="text-mute">Unmapped</span>
                      )}
                    </td>
                    <td className="td">
                      <Status tone={validationTone(m.validation_status)}>{m.validation_status}</Status>
                    </td>
                    <td className="td">{m.mapping_status}</td>
                    <td className="td">
                      <button className="btn" onClick={() => setSelectedId(m.id)}>
                        Inspect
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      {selected && (
        <section className="panel mt-4 p-4">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line pb-3">
            <h2 className="font-semibold">
              {selected.source_system}: {selected.source_code} ({selected.domain})
            </h2>
            <div className="flex gap-2">
              <button className="btn" disabled={saving} onClick={() => handleValidate(selected)}>
                Validate against catalog
              </button>
              <button className="btn btn-primary" disabled={saving || selected.mapping_status === "approved"} onClick={() => handleApprove(selected)}>
                Approve
              </button>
              <button className="btn" disabled={saving} onClick={() => openEdit(selected)}>
                Edit
              </button>
              <button className="btn btn-danger" disabled={saving} onClick={() => openReject(selected)}>
                Reject
              </button>
            </div>
          </div>

          <div className="mt-4 grid gap-4 lg:grid-cols-2">
            <div>
              <h3 className="mb-2 font-semibold">Mapping Details</h3>
              <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1 text-sm">
                <dt className="text-mute">Target System</dt>
                <dd>{selected.target_system ?? "—"}</dd>
                <dt className="text-mute">Target Code</dt>
                <dd>{selected.target_code ?? "—"}</dd>
                <dt className="text-mute">Target Display</dt>
                <dd>{selected.target_display ?? "—"}</dd>
                <dt className="text-mute">Validation</dt>
                <dd>{selected.validation_status}</dd>
                <dt className="text-mute">Updated By</dt>
                <dd>{selected.updated_by}</dd>
              </dl>
            </div>

            <div>
              <h3 className="mb-2 font-semibold">Audit History</h3>
              {history.length === 0 ? (
                <p className="text-xs text-mute">No history recorded.</p>
              ) : (
                <ul className="divide-y divide-line text-xs">
                  {history.map((h) => (
                    <li key={h.id} className="py-2">
                      <strong>{h.action}</strong> ({h.new_status} / {h.validation_status}) by {h.changed_by}
                      {h.notes && <div className="text-mute">{h.notes}</div>}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </section>
      )}

      <section className="panel mt-4">
        <div className="border-b border-line p-3.5">
          <h2 className="font-semibold">Unmapped Clinical Codes ({unmapped.length})</h2>
        </div>
        {unmapped.length === 0 ? (
          <div className="p-6 text-center text-xs text-mute">No unmapped clinical codes detected in ingested records.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-[13px]">
              <thead>
                <tr>
                  {["Source", "Domain", "Code", "Display", "Occurrences", ""].map((h) => (
                    <th key={h} scope="col" className="th">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {unmapped.map((u) => (
                  <tr key={`${u.source_system}-${u.domain}-${u.source_code}`}>
                    <td className="td">{u.source_system}</td>
                    <td className="td">{u.domain}</td>
                    <td className="td">{u.source_code}</td>
                    <td className="td">{u.source_display ?? "—"}</td>
                    <td className="td">{u.occurrence_count}</td>
                    <td className="td">
                      <button className="btn" onClick={() => openCreate(u)}>
                        Map code
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <Modal
        open={!!dlg}
        onClose={() => setDlg(null)}
        title={
          dlg?.kind === "create"
            ? "Create terminology mapping"
            : dlg?.kind === "edit"
            ? "Edit terminology mapping"
            : "Reject terminology mapping"
        }
        footer={
          <>
            <button className="btn" onClick={() => setDlg(null)}>
              Cancel
            </button>
            <button
              className="btn btn-primary"
              disabled={saving || (dlg?.kind === "create" && (!sourceSystem.trim() || !sourceCode.trim()))}
              onClick={handleConfirm}
            >
              {saving ? "Saving..." : "Confirm"}
            </button>
          </>
        }
      >
        {dlg?.kind === "create" && (
          <div className="space-y-2">
            <label className="block text-mute">
              Source System
              <input className="field" value={sourceSystem} onChange={(e) => setSourceSystem(e.target.value)} />
            </label>
            <label className="block text-mute">
              Domain
              <select className="field" value={formDomain} onChange={(e) => setFormDomain(e.target.value)}>
                {DOMAINS.filter((d) => d !== "All").map((d) => (
                  <option key={d}>{d}</option>
                ))}
              </select>
            </label>
            <label className="block text-mute">
              Source Code
              <input className="field" value={sourceCode} onChange={(e) => setSourceCode(e.target.value)} />
            </label>
            <label className="block text-mute">
              Source Display
              <input className="field" value={sourceDisplay} onChange={(e) => setSourceDisplay(e.target.value)} />
            </label>
          </div>
        )}
        {(dlg?.kind === "create" || dlg?.kind === "edit") && (
          <div className="mt-2 space-y-2">
            <label className="block text-mute">
              Target System
              <select className="field" value={targetSystem} onChange={(e) => setTargetSystem(e.target.value)}>
                {TARGET_SYSTEMS.map((s) => (
                  <option key={s}>{s}</option>
                ))}
              </select>
            </label>
            <label className="block text-mute">
              Target Code
              <input className="field" value={targetCode} onChange={(e) => setTargetCode(e.target.value)} />
            </label>
            <label className="block text-mute">
              Target Display
              <input className="field" value={targetDisplay} onChange={(e) => setTargetDisplay(e.target.value)} />
            </label>
          </div>
        )}
        <label className="mt-2 block text-mute">
          Notes
          <textarea className="field" rows={2} value={note} onChange={(e) => setNote(e.target.value)} />
        </label>
      </Modal>
    </>
  );
}
