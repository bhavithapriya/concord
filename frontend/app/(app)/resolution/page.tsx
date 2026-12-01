"use client";
import { Suspense, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { PageHeader } from "@/components/layout/PageHeader";
import { EmptyState, ErrorState } from "@/components/ui/EmptyState";
import { Modal } from "@/components/ui/Modal";
import { Skeleton } from "@/components/ui/Skeleton";
import { Status } from "@/components/ui/Status";
import { AnalysisPanel, ConfidenceBar, FactorList, OutcomeChip, RecordCard, TierChip, recommendation } from "@/components/healthcare/Case";
import { api, ApiError, isMock, type PatientSourceRecord } from "@/lib/api";
import { useMask, useStore } from "@/lib/store";
import { hasConflict, outcomeOf } from "@/lib/similarity";
import type { CaseStatus, MatchingResponse, SourceRecordId } from "@/lib/types";
type Kind = "confirm" | "reject" | "correct" | "unlink" | null;
const REJECT = ["Different person", "Different date of birth", "Data entry error", "Other"], UNLINK = ["Wrong patient", "Linked in error", "Data entry error", "Other"];
const TONE: Record<CaseStatus, "ok" | "info" | "warn" | "err"> = { Open: "info", Pending: "warn", Escalated: "err", Confirmed: "ok", Rejected: "info", Unlinked: "warn", "Auto-matched": "ok", "Auto-rejected": "info" };

function DemoResolution() {
  const sp = useSearchParams(), router = useRouter(), s = useStore();
  const { cases, loading, error, reload, thresholds, revealed } = s;
  const [k, setK] = useState<Kind>(null), [note, setNote] = useState(""), [reason, setReason] = useState(""), [ack, setAck] = useState(false), [fi, setFi] = useState(0), [side, setSide] = useState<"a" | "b">("a"), [val, setVal] = useState("");
  if (error) return <ErrorState message={error} onRetry={reload} />;
  if (loading && !cases.length) return <Skeleton rows={8} />;
  const c = cases.find((x) => x.id === sp.get("c")) ?? cases.find((x) => !x.auto) ?? cases[0];
  if (!c) return <EmptyState title="No identity resolution cases require review." />;
  const conflict = hasConflict(c.fields), outcome = c.auto ?? outcomeOf(c.confidence, conflict, thresholds);
  const done = ["Confirmed", "Rejected", "Unlinked"].includes(c.status);
  const open = (x: Exclude<Kind, null>) => { setK(x); setNote(""); setAck(false); setVal(""); setFi(0); setSide("a"); setReason(x === "reject" ? REJECT[0] : UNLINK[0]); };
  const close = () => setK(null);
  const join = (r?: string) => (r ? `${r}. ` : "") + note.trim();
  const confirmDecision = (status: "Confirmed" | "Rejected") => { const n = join(status === "Rejected" ? reason : undefined); close(); s.stepUp("record this decision", () => s.decide(c.id, status, n), false); };
  return (
    <>
      <PageHeader title="Identity Resolution" description="Compare two patient records and record a decision. Synthetic demo data." />
      <section className="panel mb-4">
        <div className="flex flex-wrap items-center gap-3 border-b border-line p-3">
          <label className="text-xs text-mute">Case <select className="ml-1 rounded border border-line bg-surf px-2 py-1 text-sm text-ink" value={c.id} onChange={(e) => router.push(`/resolution?c=${e.target.value}`)}>{cases.map((x) => <option key={x.id}>{x.id}</option>)}</select></label>
          <Status tone={TONE[c.status]}>{c.status}</Status><span className="text-xs text-mute">Priority {c.priority} · open {c.age} · {c.reviewer}</span></div>
        {c.stale && <div role="status" className="flex items-center gap-3 bg-infobg p-3 text-info">Data was corrected, so the confidence below is out of date.<button className="btn text-ink" onClick={() => s.rerun(c.id)}>Re-run analysis</button></div>}
        {done && <div className="bg-infobg p-3 text-info">Decision recorded: {c.status.toLowerCase()}. Use Undo in the notice or Keep pending to reopen.</div>}
      </section>
      <div className="grid gap-4 lg:grid-cols-[1fr_200px_1fr]">
        <RecordCard side="a" id={c.patientAId} fields={c.fields} revealed={revealed} />
        <section className="panel h-fit p-4 text-center"><div className="text-xs text-mute">Match confidence</div><div className="text-4xl font-semibold">{c.confidence}%</div><ConfidenceBar value={c.confidence} t={thresholds} /><div aria-hidden className="my-2 text-2xl text-mute">↔</div><TierChip c={c.confidence} t={thresholds} />
          <div className="mt-3 text-xs text-mute">AI recommendation<div className="mt-1"><OutcomeChip o={outcome} /></div></div><p className="mt-3 text-xs text-mute">AI-assisted analysis. A reviewer makes the decision.</p></section>
        <RecordCard side="b" id={c.patientBId} fields={c.fields} revealed={revealed} />
      </div>
      <div className="mt-4 grid gap-4 lg:grid-cols-2">
        <section className="panel"><div className="border-b border-line p-3.5"><h3 className="font-semibold">Why was this sent for review?</h3></div><FactorList fields={c.fields} recommendation={recommendation(c.confidence, conflict, thresholds)} /></section>
        <section className="panel"><div className="border-b border-line p-3.5"><h3 className="font-semibold">Audit trail</h3></div><ul className="divide-y divide-line">{c.log.map((l, i) => <li key={i} className="px-4 py-3">{l.text}<div className="text-xs text-mute">{l.at}</div></li>)}</ul></section>
      </div>
      <div className="mt-4"><AnalysisPanel run={c.run} /></div>
      <div className="sticky bottom-0 z-[7] mt-4 flex flex-wrap items-center gap-2 rounded-lg border border-line bg-surf p-3 shadow">
        <b className="mr-auto">Decision</b>
        {c.auto ? <><button className="btn" onClick={() => s.spot(c.id)}>Spot check OK</button><button className="btn" onClick={() => s.flag(c.id)}>Flag for review</button></> : <>
          <button className="btn btn-primary" disabled={c.status === "Confirmed"} onClick={() => open("confirm")}>Confirm match</button>
          <button className="btn btn-danger" disabled={c.status === "Rejected"} onClick={() => open("reject")}>Reject match</button>
          <button className="btn" onClick={() => s.decide(c.id, "Pending", "")}>Keep pending</button><button className="btn" onClick={() => s.decide(c.id, "Escalated", "")}>Escalate</button>
          <button className="btn" onClick={() => open("correct")}>Correct data</button>{c.status === "Confirmed" && <button className="btn btn-danger" onClick={() => open("unlink")}>Unlink match</button>}</>}
      </div>

      <Modal open={k === "confirm"} title="Confirm match?" onClose={close} footer={<><button className="btn" onClick={close}>Cancel</button><button className="btn btn-primary" disabled={conflict && !ack} onClick={() => confirmDecision("Confirmed")}>Confirm match</button></>}>
        <p className="text-mute">This links {c.patientAId} and {c.patientBId} as the same patient. The decision is written to the audit log.</p>
        {conflict && <label className="flex items-center gap-2"><input type="checkbox" checked={ack} onChange={(e) => setAck(e.target.checked)} /> I compared the conflicting fields</label>}
        <label className="block text-mute">Note (optional)<textarea className="field" rows={2} value={note} onChange={(e) => setNote(e.target.value)} /></label></Modal>
      <Modal open={k === "reject"} title="Reject match?" onClose={close} footer={<><button className="btn" onClick={close}>Cancel</button><button className="btn btn-primary" onClick={() => confirmDecision("Rejected")}>Reject match</button></>}>
        <p className="text-mute">{c.patientAId} and {c.patientBId} stay separate patients. The decision is written to the audit log.</p>
        <label className="block text-mute">Reason (required)<select className="field" value={reason} onChange={(e) => setReason(e.target.value)}>{REJECT.map((x) => <option key={x}>{x}</option>)}</select></label>
        <label className="block text-mute">Note (optional)<textarea className="field" rows={2} value={note} onChange={(e) => setNote(e.target.value)} /></label></Modal>
      <Modal open={k === "unlink"} title="Unlink match?" onClose={close} footer={<><button className="btn" onClick={close}>Cancel</button><button className="btn btn-primary" disabled={!note.trim()} onClick={() => { const n = join(reason); close(); s.stepUp("unlink this match", () => s.decide(c.id, "Unlinked", n), true); }}>Unlink match</button></>}>
        <p className="text-mute">{c.patientAId} and {c.patientBId} become separate patients again. Anything already shared may need follow-up. The decision is logged.</p>
        <label className="block text-mute">Reason<select className="field" value={reason} onChange={(e) => setReason(e.target.value)}>{UNLINK.map((x) => <option key={x}>{x}</option>)}</select></label>
        <label className="block text-mute">Note (required)<textarea className="field" rows={2} value={note} onChange={(e) => setNote(e.target.value)} /></label></Modal>
      <Modal open={k === "correct"} title="Correct record data" onClose={close} footer={<><button className="btn" onClick={close}>Cancel</button><button className="btn btn-primary" disabled={!val.trim() || !note.trim()} onClick={() => { s.correct(c.id, fi, side, val.trim(), note.trim()); close(); }}>Apply correction</button></>}>
        <p className="text-mute">Fix a value that was entered wrongly. The change is logged and the analysis must be re-run.</p>
        <label className="block text-mute">Field<select className="field" value={fi} onChange={(e) => setFi(+e.target.value)}>{c.fields.map((f, i) => <option key={f.label} value={i}>{f.label}</option>)}</select></label>
        <label className="block text-mute">Record<select className="field" value={side} onChange={(e) => setSide(e.target.value as "a" | "b")}><option value="a">Hospital A</option><option value="b">Hospital B</option></select></label>
        <label className="block text-mute">New value<input className="field" value={val} onChange={(e) => setVal(e.target.value)} /></label>
        <label className="block text-mute">Note (required)<textarea className="field" rows={2} value={note} onChange={(e) => setNote(e.target.value)} /></label></Modal>
    </>
  );
}

function isSourceRecordId(value: string): value is SourceRecordId {
  return /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/i.test(value.trim());
}

function LiveMatchingPage() {
  const mask = useMask();
  const [sourcesA, setSourcesA] = useState<PatientSourceRecord[]>([]);
  const [sourcesB, setSourcesB] = useState<PatientSourceRecord[]>([]);
  const [filterA, setFilterA] = useState("");
  const [filterB, setFilterB] = useState("");
  const [sourcesLoading, setSourcesLoading] = useState(true);
  const [sourcesError, setSourcesError] = useState<string | null>(null);
  const [patientA, setPatientA] = useState("");
  const [patientB, setPatientB] = useState("");
  const [result, setResult] = useState<MatchingResponse | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadSources = useCallback(async () => {
    setSourcesLoading(true);
    setSourcesError(null);
    try {
      const [a, b] = await Promise.all([
        api.listPatientSources("Hospital A", 100, 0),
        api.listPatientSources("Hospital B", 100, 0),
      ]);
      setSourcesA(a);
      setSourcesB(b);
      if (a.length > 0 && !patientA) setPatientA(a[0].source_record_id);
      if (b.length > 0 && !patientB) setPatientB(b[0].source_record_id);
    } catch (e) {
      setSourcesError(e instanceof ApiError ? e.message : "Unable to load source records.");
    } finally {
      setSourcesLoading(false);
    }
  }, [patientA, patientB]);

  useEffect(() => {
    void loadSources();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const filteredA = sourcesA.filter((s) =>
    `${s.source_patient_id} ${s.source_record_id}`.toLowerCase().includes(filterA.trim().toLowerCase())
  );
  const filteredB = sourcesB.filter((s) =>
    `${s.source_patient_id} ${s.source_record_id}`.toLowerCase().includes(filterB.trim().toLowerCase())
  );

  const run = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const sourceA = patientA.trim();
    const sourceB = patientB.trim();
    if (!isSourceRecordId(sourceA) || !isSourceRecordId(sourceB)) {
      setError("Select or enter valid PatientSource source-record UUIDs for both records.");
      return;
    }
    if (sourceA === sourceB) {
      setError("Choose two different source records.");
      return;
    }
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      const res = await api.runMatching({ patient_a_id: sourceA, patient_b_id: sourceB });
      setResult(res);
      window.dispatchEvent(new Event("concord:reviews-updated"));
    } catch (e) {
      setError(
        e instanceof ApiError
          ? e.message
          : "The matching request failed. Check the connection and try again."
      );
    } finally {
      setBusy(false);
    }
  };

  const confidencePct = result
    ? Math.round(result.confidence <= 1 ? result.confidence * 100 : result.confidence)
    : 0;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Identity Resolution"
        description="Compare cross-hospital patient source records using the LangGraph AI matching workflow."
      >
        <button
          type="button"
          className="btn"
          disabled={sourcesLoading}
          onClick={() => void loadSources()}
        >
          {sourcesLoading ? "Refreshing…" : "Refresh sources"}
        </button>
      </PageHeader>

      <section className="panel p-5">
        <div>
          <h2 className="text-sm font-semibold text-ink">Select Cross-Hospital Source Records</h2>
          <p className="mt-1 text-xs text-mute">
            Choose one Hospital A record and one Hospital B record, or enter source-record UUIDs directly.
          </p>
        </div>

        {sourcesError && (
          <div className="mt-3">
            <ErrorState message={sourcesError} onRetry={() => void loadSources()} />
          </div>
        )}

        <form className="mt-4 grid gap-5 md:grid-cols-2" onSubmit={(event) => void run(event)}>
          <div className="rounded-xl border border-line bg-canvas/50 p-4">
            <div className="mb-2 flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-ink">
                Hospital A Source
              </span>
              <Status tone="info">{filteredA.length} records</Status>
            </div>
            {sourcesA.length > 0 && (
              <>
                <input
                  type="search"
                  aria-label="Filter Hospital A records"
                  placeholder="Filter Hospital A by ID..."
                  value={filterA}
                  onChange={(e) => setFilterA(e.target.value)}
                  className="field mt-0 mb-2 text-xs"
                />
                <select
                  aria-label="Hospital A source record"
                  className="field mt-0"
                  value={patientA}
                  onChange={(e) => setPatientA(e.target.value)}
                >
                  {filteredA.map((s) => (
                    <option key={s.source_record_id} value={s.source_record_id}>
                      {s.source_patient_id} ({s.source_record_id.slice(0, 8)}…)
                    </option>
                  ))}
                </select>
              </>
            )}
            <label className="mt-2.5 block text-xs text-mute">
              Patient A Source-Record UUID
              <input
                required
                className="field font-mono text-xs"
                autoComplete="off"
                value={patientA}
                onChange={(event) => setPatientA(event.target.value)}
              />
            </label>
          </div>

          <div className="rounded-xl border border-line bg-canvas/50 p-4">
            <div className="mb-2 flex items-center justify-between">
              <span className="text-xs font-semibold uppercase tracking-wider text-ink">
                Hospital B Source
              </span>
              <Status tone="info">{filteredB.length} records</Status>
            </div>
            {sourcesB.length > 0 && (
              <>
                <input
                  type="search"
                  aria-label="Filter Hospital B records"
                  placeholder="Filter Hospital B by ID..."
                  value={filterB}
                  onChange={(e) => setFilterB(e.target.value)}
                  className="field mt-0 mb-2 text-xs"
                />
                <select
                  aria-label="Hospital B source record"
                  className="field mt-0"
                  value={patientB}
                  onChange={(e) => setPatientB(e.target.value)}
                >
                  {filteredB.map((s) => (
                    <option key={s.source_record_id} value={s.source_record_id}>
                      {s.source_patient_id} ({s.source_record_id.slice(0, 8)}…)
                    </option>
                  ))}
                </select>
              </>
            )}
            <label className="mt-2.5 block text-xs text-mute">
              Patient B Source-Record UUID
              <input
                required
                className="field font-mono text-xs"
                autoComplete="off"
                value={patientB}
                onChange={(event) => setPatientB(event.target.value)}
              />
            </label>
          </div>

          <div className="flex flex-wrap items-center justify-between gap-3 md:col-span-2">
            <p className="text-xs text-mute">
              Running matching invokes the LangGraph AI matching workflow and persists the result in PostgreSQL.
            </p>
            <button className="btn btn-primary" type="submit" disabled={busy}>
              {busy ? "Running AI matching…" : "Run Identity Matching"}
            </button>
          </div>
        </form>

        {error && (
          <p role="alert" className="mt-4 rounded-lg border border-err/30 bg-errbg p-3 text-sm text-err">
            {error}
          </p>
        )}
      </section>

      {result && (
        <section className="panel animate-fade-in p-6" aria-live="polite">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-line pb-4">
            <div>
              <h2 className="text-base font-semibold text-ink">LangGraph Matching Result</h2>
              <p className="mt-0.5 font-mono text-xs text-mute">
                Match ID: {result.match_result_id}
              </p>
            </div>
            <div className="flex items-center gap-2">
              <Status
                tone={
                  result.decision === "MATCH"
                    ? "ok"
                    : result.decision === "REVIEW"
                      ? "warn"
                      : "info"
                }
              >
                {result.decision}
              </Status>
              {result.decision === "REVIEW" && (
                <Link href="/review" className="btn btn-primary">
                  Open Review Queue
                </Link>
              )}
            </div>
          </div>

          {/* Decision Guidance Banner */}
          <div className="mt-4 rounded-xl border border-line bg-canvas/60 p-4 text-xs text-ink">
            {result.decision === "MATCH" && (
              <span>
                <strong>Strong Identity Evidence (MATCH):</strong> Matched fields and reasoning support linking these records. Patient records are not automatically merged without governance.
              </span>
            )}
            {result.decision === "NO_MATCH" && (
              <span>
                <strong>Separate Identities (NO_MATCH):</strong> Evidence indicates distinct patients. Records remain separate.
              </span>
            )}
            {result.decision === "REVIEW" && (
              <span>
                <strong>Human Review Required (REVIEW):</strong> Conflicting or insufficient evidence detected. Uncertain cases are never auto-resolved—send to the Human Review Queue.
              </span>
            )}
          </div>

          <div className="mt-5 grid gap-6 lg:grid-cols-12">
            <div className="rounded-xl border border-line bg-canvas/40 p-4 lg:col-span-4">
              <div className="text-xs font-medium text-mute">Backend Confidence Score</div>
              <div className="mt-1 text-3xl font-bold text-ink">{confidencePct}%</div>
              <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-line">
                <div
                  className={`h-full rounded-full ${
                    result.decision === "MATCH"
                      ? "bg-accent"
                      : result.decision === "REVIEW"
                        ? "bg-action"
                        : "bg-err"
                  }`}
                  style={{ width: `${Math.max(0, Math.min(100, confidencePct))}%` }}
                />
              </div>
              <div className="mt-3 space-y-1 font-mono text-[11px] text-mute">
                <div className="truncate">A: {result.patient_a_id}</div>
                <div className="truncate">B: {result.patient_b_id}</div>
              </div>
            </div>

            <div className="space-y-4 lg:col-span-8">
              <div>
                <div className="mb-1.5 text-xs font-semibold text-ink">Matched Fields</div>
                {result.matched_fields.length ? (
                  <div className="flex flex-wrap gap-1.5">
                    {result.matched_fields.map((f) => (
                      <Status key={f} tone="ok">
                        {f}
                      </Status>
                    ))}
                  </div>
                ) : (
                  <p className="text-xs text-mute">None returned</p>
                )}
              </div>

              <div>
                <div className="mb-1.5 text-xs font-semibold text-ink">Conflicting Fields</div>
                {result.conflicting_fields.length ? (
                  <div className="flex flex-wrap gap-1.5">
                    {result.conflicting_fields.map((f) => (
                      <Status key={f} tone="err">
                        {f}
                      </Status>
                    ))}
                  </div>
                ) : (
                  <p className="text-xs text-mute">None returned</p>
                )}
              </div>

              <div>
                <div className="mb-1 text-xs font-semibold text-ink">LLM Reasoning &amp; Evidence</div>
                <p className="rounded-xl border border-line bg-canvas/50 p-3 text-sm whitespace-pre-wrap text-ink">
                  {result.reason
                    ? mask.revealed
                      ? result.reason
                      : "Hidden while patient privacy masking is active."
                    : "No reason returned by the backend."}
                </p>
              </div>
            </div>
          </div>

          {!!result.terminology_mappings.length && (
            <div className="mt-5">
              <div className="mb-1.5 text-xs font-semibold text-ink">Terminology Mappings</div>
              <pre className="overflow-auto rounded-xl border border-line bg-canvas p-3 text-xs">
                {JSON.stringify(result.terminology_mappings, null, 2)}
              </pre>
            </div>
          )}
        </section>
      )}
    </div>
  );
}

export default function ResolutionPage() {
  return isMock
    ? <Suspense fallback={<Skeleton rows={8} />}><DemoResolution /></Suspense>
    : <LiveMatchingPage />;
}
