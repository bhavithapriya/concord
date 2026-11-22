"use client";
import { useCallback, useEffect, useMemo, useState } from "react";
import { PageHeader } from "@/components/layout/PageHeader";
import { EmptyState, ErrorState } from "@/components/ui/EmptyState";
import { Modal } from "@/components/ui/Modal";
import { Skeleton } from "@/components/ui/Skeleton";
import { Status } from "@/components/ui/Status";
import { api, isMock } from "@/lib/api";
import { useMask } from "@/lib/store";
import type { Patient, PatientResponse } from "@/lib/types";
const FILTERS = ["All", "Resolved", "Needs review", "Conflict", "Pending"] as const;
const TONE = { Resolved: "ok", "Needs review": "warn", Conflict: "err", Pending: "info" } as const;
export default function PatientsPage() {
  const m = useMask(); const [rows, setRows] = useState<Patient[] | null>(null), [err, setErr] = useState<string | null>(null);
  const [detailId, setDetailId] = useState<string | null>(null), [detail, setDetail] = useState<PatientResponse | null>(null);
  const [detailLoading, setDetailLoading] = useState(false), [detailError, setDetailError] = useState<string | null>(null);
  const [q, setQ] = useState(""), [f, setF] = useState<(typeof FILTERS)[number]>("All"), [page, setPage] = useState(0), [sort, setSort] = useState<keyof Patient>("name");
  const load = useCallback(() => { setErr(null); setRows(null); api.listPatients().then(setRows).catch((e: unknown) => setErr(e instanceof Error ? e.message : "Unable to load patient records.")); }, []);
  useEffect(load, [load]);
  const view = useMemo(() => (rows ?? []).filter((p) => (f === "All" || p.resolution === f) && `${p.concordId} ${p.sourceId ?? ""}`.toLowerCase().includes(q.toLowerCase()) || (!!q && m.revealed && p.name.toLowerCase().includes(q.toLowerCase()) && (f === "All" || p.resolution === f))).sort((a, b) => String(a[sort]).localeCompare(String(b[sort]))), [rows, q, f, sort, m.revealed]);
  const pages = Math.max(1, Math.ceil(view.length / 6)), cur = Math.min(page, pages - 1), slice = view.slice(cur * 6, cur * 6 + 6);
  const openDetails = async (id: string) => {
    setDetailId(id); setDetail(null); setDetailError(null); setDetailLoading(true);
    try { setDetail(await api.getPatient(id)); }
    catch (e) { setDetailError(e instanceof Error ? e.message : "Unable to load patient details."); }
    finally { setDetailLoading(false); }
  };
  const closeDetails = () => { setDetailId(null); setDetail(null); setDetailError(null); };
  const cols: [keyof Patient, string][] = [["concordId", "Concord ID"], ["sourceId", "Source ID"], ["name", "Name"], ["dob", "Date of birth"], ["gender", "Gender"], ["hospital", "Source hospital"], ["resolution", "Resolution"], ["updatedAt", "Updated"]];
  return (
    <>
      <PageHeader title="Patients" description="Unified patient records across connected hospitals." />
      <section className="panel">
        <div className="flex flex-wrap items-center gap-3 border-b border-line p-3">
          <input type="search" aria-label="Search patients" placeholder={m.revealed ? "Search name or ID" : "Search by ID (names are hidden)"} className="w-64 max-w-full rounded border border-line bg-surf px-2 py-1.5" value={q} onChange={(e) => { setQ(e.target.value); setPage(0); }} />
          <label className="flex items-center gap-2 text-xs text-mute">Resolution<select className="rounded border border-line bg-surf px-2 py-1.5 text-sm" value={f} onChange={(e) => { setF(e.target.value as typeof f); setPage(0); }}>{FILTERS.map((x) => <option key={x}>{x}</option>)}</select></label>
        </div>
        {err ? <ErrorState message="Unable to load patient records." onRetry={load} /> : !rows ? <Skeleton rows={6} /> : slice.length === 0 ? <EmptyState title="No patient records found." hint="Change the search or status filter." action={<button className="btn" onClick={() => { setQ(""); setF("All"); }}>Clear filters</button>} /> : (
          <>
            <div className="max-h-[70vh] overflow-auto"><table className="w-full text-[13px]"><thead><tr>{cols.map(([k, l]) => <th key={k} scope="col" aria-sort={sort === k ? "ascending" : "none"} className="th sticky top-0 bg-surf"><button onClick={() => setSort(k)} className="font-medium">{l}{sort === k ? " ↑" : ""}</button></th>)}<th className="th sticky top-0 bg-surf">Details</th></tr></thead>
              <tbody>{slice.map((p) => <tr key={p.concordId} className="hover:bg-canvas"><td className="td">{p.concordId}</td><td className="td">{p.sourceId ?? "Not provided by API"}</td><td className="td">{m.name(p.name)}</td><td className="td">{m.dob(p.dob)}</td><td className="td">{p.gender}</td><td className="td">{p.hospital ?? "Not provided by API"}</td><td className="td">{p.resolution ? p.resolution === "Resolved" ? "Resolved" : <Status tone={TONE[p.resolution]}>{p.resolution}</Status> : "Not provided by API"}</td><td className="td">{p.updatedAt ?? "Not provided by API"}</td><td className="td"><button className="btn whitespace-nowrap" disabled={isMock} onClick={() => void openDetails(p.concordId)}>{isMock ? "Details unavailable" : "View details"}</button></td></tr>)}</tbody></table></div>
            <div className="flex items-center justify-between p-3 text-xs text-mute"><span>{cur * 6 + 1}–{cur * 6 + slice.length} of {view.length}</span><span className="space-x-2"><button className="btn" disabled={cur === 0} onClick={() => setPage(cur - 1)}>Previous</button><button className="btn" disabled={cur >= pages - 1} onClick={() => setPage(cur + 1)}>Next</button></span></div>
          </>)}
      </section>
      <p className="mt-4 text-xs text-mute">{isMock ? "Synthetic data only. " : "Source records, hospital, resolution status, and update time are not returned by the patient API. "}Export is disabled until the backend enforces export permissions.</p>
      <Modal open={detailId !== null} title="Patient details" onClose={closeDetails}>
        {detailLoading ? <p role="status" className="text-sm text-mute">Loading patient details…</p>
          : detailError ? <div><p role="alert" className="text-sm text-err">{detailError}</p><button className="btn mt-2" onClick={() => detailId && void openDetails(detailId)}>Retry</button></div>
            : detail && <dl className="grid grid-cols-[auto_1fr] gap-x-4 gap-y-2 text-sm">
              <dt className="text-mute">Concord patient ID</dt><dd className="break-all font-mono text-xs">{detail.concord_patient_id}</dd>
              <dt className="text-mute">Name</dt><dd>{m.name([detail.first_name, detail.middle_name, detail.last_name].filter(Boolean).join(" "))}</dd>
              <dt className="text-mute">Date of birth</dt><dd>{m.dob(detail.date_of_birth)}</dd>
              <dt className="text-mute">Gender</dt><dd>{detail.gender || "Not provided"}</dd>
              <dt className="text-mute">Phone</dt><dd>{detail.phone ? m.field("Phone", detail.phone) : "Not provided"}</dd>
              <dt className="text-mute">Address</dt><dd>{detail.address ? m.field("Address", detail.address) : "Not provided"}</dd>
            </dl>}
      </Modal>
    </>
  );
}
