"use client";
import { Fragment, useCallback, useEffect, useState } from "react";
import Link from "next/link";
import clsx from "clsx";
import { ClipboardCheck, RefreshCw, Search, ShieldCheck } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { ConfidenceMeter } from "@/components/ui/ConfidenceMeter";
import { EmptyState, ErrorState } from "@/components/ui/EmptyState";
import { LoadingSkeleton } from "@/components/ui/LoadingSkeleton";
import { Modal } from "@/components/ui/Modal";
import { Skeleton } from "@/components/ui/Skeleton";
import { StatCard } from "@/components/ui/StatCard";
import { Status } from "@/components/ui/Status";
import { TierChip } from "@/components/healthcare/Case";
import { api, ApiError, isMock } from "@/lib/api";
import { useMask, useStore } from "@/lib/store";
import type { FeedbackResponse, MatchResultId, PatientResponse, PendingReview, ReviewId, ReviewResponse } from "@/lib/types";

const TABS = [["review", "Needs review"], ["match", "Auto-matched"], ["nomatch", "Auto-rejected"], ["all", "All"]] as const;
const STAT = ["All", "Open", "Pending", "Escalated", "Confirmed", "Rejected", "Unlinked"];

function messageOf(error: unknown) {
  return error instanceof ApiError ? error.message : "The request failed. Check the connection and try again.";
}

function DemoReviewPage() {
  const { cases, loading, error, reload, thresholds } = useStore(); const m = useMask();
  const [tab, setTab] = useState<(typeof TABS)[number][0]>("review"), [pri, setPri] = useState("All"), [st, setSt] = useState("All");
  const openN = cases.filter((c) => !c.auto && ["Open", "Pending", "Escalated"].includes(c.status)).length;
  const rows = cases.filter((c) => (tab === "all" || (tab === "review" ? !c.auto : tab === "match" ? c.auto === "MATCH" : c.auto === "NO_MATCH")) && (pri === "All" || c.priority === pri) && (st === "All" || c.status === st));
  return (
    <>
      <PageHeader title="Review Queue" description="Cases that need a human decision before records are linked. Auto-decided cases can be spot-checked." />
      <section className="panel">
        <div role="group" aria-label="Case type" className="flex gap-1 overflow-x-auto border-b border-line px-3 pt-2">{TABS.map(([k, l]) => <button key={k} aria-pressed={tab === k} onClick={() => setTab(k)} className={clsx("whitespace-nowrap border-b-2 px-3 py-2", tab === k ? "border-accent font-semibold" : "border-transparent text-mute")}>{l}{k === "review" ? ` (${openN})` : ""}</button>)}</div>
        <div className="flex flex-wrap gap-4 border-b border-line p-3 text-xs text-mute">
          <label>Priority <select className="ml-1 rounded border border-line bg-surf px-2 py-1 text-sm" value={pri} onChange={(e) => setPri(e.target.value)}>{["All", "High", "Medium", "Low"].map((x) => <option key={x}>{x}</option>)}</select></label>
          <label>Status <select className="ml-1 rounded border border-line bg-surf px-2 py-1 text-sm" value={st} onChange={(e) => setSt(e.target.value)}>{STAT.map((x) => <option key={x}>{x}</option>)}</select></label></div>
        {error ? <ErrorState message={error} onRetry={reload} /> : loading && !cases.length ? <Skeleton rows={5} /> : rows.length === 0 ? <EmptyState title="No identity resolution cases require review." hint="No cases match these filters." action={<button className="btn" onClick={() => { setPri("All"); setSt("All"); }}>Clear filters</button>} /> : (
          <div className="max-h-[70vh] overflow-auto"><table className="w-full text-[13px]"><thead><tr>{["Case", "Patient A", "Patient B", "Hospitals", "Confidence", "Reason", "Age", "Priority", "Reviewer", "Status"].map((h) => <th key={h} scope="col" className="th sticky top-0 bg-surf">{h}</th>)}</tr></thead>
            <tbody>{rows.map((c) => <tr key={c.id} className="hover:bg-canvas"><td className="td"><Link className="font-medium text-lnk hover:underline" href={`/resolution?c=${c.id}`}>{c.id}</Link></td>
              <td className="td">{m.name(c.fields[0].a)}<div className="text-xs text-mute">{c.patientAId}</div></td><td className="td">{m.name(c.fields[0].b)}<div className="text-xs text-mute">{c.patientBId}</div></td><td className="td">A → B</td>
              <td className="td">{c.confidence}%<div className="mt-1">{c.confidence >= thresholds.match ? "High confidence" : <TierChip c={c.confidence} t={thresholds} />}</div></td><td className="td">{c.reason}</td><td className="td">{c.age}</td>
              <td className="td">{c.priority === "High" ? <b>High</b> : c.priority}</td><td className="td">{c.reviewer}</td>
              <td className="td">{["Open", "Confirmed", "Rejected", "Auto-matched", "Auto-rejected"].includes(c.status) ? c.status : <Status tone={c.status === "Escalated" ? "err" : "warn"}>{c.status}</Status>}</td></tr>)}</tbody></table></div>)}
      </section>
      <p className="mt-4 text-xs text-mute">Synthetic demo data only.</p>
    </>
  );
}

function FeedbackPanel({ reviewId }: { reviewId: ReviewId }) {
  const [items, setItems] = useState<FeedbackResponse[]>([]);
  const [feedbackType, setFeedbackType] = useState("");
  const [feedbackText, setFeedbackText] = useState("");
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await api.getFeedback(reviewId);
      setItems(response.items);
    } catch (e) {
      setError(messageOf(e));
    } finally {
      setLoading(false);
    }
  }, [reviewId]);
  useEffect(() => { void load(); }, [load]);

  const submit = async (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    if (submitting || !feedbackType.trim()) return;
    setSubmitting(true);
    setError(null);
    setNotice(null);
    try {
      await api.submitFeedback(reviewId, {
        feedback_type: feedbackType.trim(),
        ...(feedbackText.trim() ? { feedback_text: feedbackText.trim() } : {}),
      });
      setFeedbackType("");
      setFeedbackText("");
      setNotice("Feedback saved for future evaluation.");
      await load();
    } catch (e) {
      setError(messageOf(e));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <section className="mt-3 rounded border border-line p-3">
      <h4 className="font-medium">Reviewer feedback</h4>
      <form className="mt-2 grid gap-2 sm:grid-cols-[1fr_2fr_auto]" onSubmit={submit}>
        <label className="text-xs text-mute">Feedback type
          <input required maxLength={30} className="field mt-1" value={feedbackType} onChange={(e) => setFeedbackType(e.target.value)} />
        </label>
        <label className="text-xs text-mute">Feedback text (optional)
          <input className="field mt-1" value={feedbackText} onChange={(e) => setFeedbackText(e.target.value)} />
        </label>
        <button className="btn btn-primary self-end" type="submit" disabled={submitting || !feedbackType.trim()}>{submitting ? "Saving…" : "Submit feedback"}</button>
      </form>
      {notice && <p role="status" className="mt-2 text-sm text-ok">{notice}</p>}
      {error && <p role="alert" className="mt-2 text-sm text-err">{error}</p>}
      {loading ? <p className="mt-2 text-sm text-mute">Loading feedback…</p> : items.length ? (
        <ul className="mt-3 divide-y divide-line">{items.map((item) => <li key={item.feedback_id} className="py-2 text-sm">
          <b>{item.feedback_type}</b>{item.feedback_text && <span>: {item.feedback_text}</span>}<time className="ml-2 text-xs text-mute">{new Date(item.created_at).toLocaleString()}</time>
        </li>)}</ul>
      ) : <p className="mt-2 text-sm text-mute">No feedback has been submitted for this review.</p>}
      <p className="mt-2 text-xs text-mute">Feedback is stored for future evaluation; it does not automatically fine-tune the LLM.</p>
    </section>
  );
}

function PatientReviewComparison({ item }: { item: PendingReview }) {
  const mask = useMask();
  const [patients, setPatients] = useState<[PatientResponse, PatientResponse] | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const load = useCallback(async () => {
    setLoading(true); setError(null);
    try {
      const [patientA, patientB] = await Promise.all([
        api.getPatient(item.concord_patient_id_a),
        api.getPatient(item.concord_patient_id_b),
      ]);
      setPatients([patientA, patientB]);
    } catch (e) {
      setError(messageOf(e));
    } finally {
      setLoading(false);
    }
  }, [item.concord_patient_id_a, item.concord_patient_id_b]);
  useEffect(() => { void load(); }, [load]);
  const displayName = (patient: PatientResponse) => mask.name([patient.first_name, patient.middle_name, patient.last_name].filter(Boolean).join(" "));
  const fields = (patient: PatientResponse) => [
    ["Name", displayName(patient)],
    ["Date of birth", mask.dob(patient.date_of_birth)],
    ["Gender", patient.gender],
    ["Phone", patient.phone ? mask.field("Phone", patient.phone) : "Not provided"],
    ["Address", patient.address ? mask.field("Address", patient.address) : "Not provided"],
  ] as const;
  if (loading) return <p role="status" className="p-3 text-sm text-mute">Loading masked patient details…</p>;
  if (error) return <div className="p-3"><p role="alert" className="text-sm text-err">{error}</p><button className="btn mt-2" onClick={() => void load()}>Retry</button></div>;
  if (!patients) return null;
  return <div className="grid gap-3 p-3 md:grid-cols-2">
    {patients.map((patient, index) => <section key={patient.concord_patient_id} className="rounded border border-line p-3">
      <h3 className="mb-2 text-sm font-semibold">Patient {index === 0 ? "A" : "B"}</h3>
      <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-xs">
        {fields(patient).map(([label, value]) => <Fragment key={label}><dt className="text-mute">{label}</dt><dd className="break-words">{value || "Not provided"}</dd></Fragment>)}
      </dl>
    </section>)}
  </div>;
}

const RISK_FILTERS = ["All", "High Risk (<75%)", "Medium (75-89%)", "High (>=90%)"] as const;
const PAGE_SIZE = 10;

function LiveReviewPage() {
  const { user } = useStore();
  const mask = useMask();
  const [items, setItems] = useState<PendingReview[]>([]);
  const [completed, setCompleted] = useState<ReviewResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState<MatchResultId | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [expandedId, setExpandedId] = useState<MatchResultId | null>(null);
  const [confirmAction, setConfirmAction] = useState<{ item: PendingReview; decision: "MATCH" | "NO_MATCH" } | null>(null);
  const [correctionNote, setCorrectionNote] = useState("");
  const [q, setQ] = useState("");
  const [riskFilter, setRiskFilter] = useState<(typeof RISK_FILTERS)[number]>("All");
  const [page, setPage] = useState(0);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await api.getPendingReviews(50, 0);
      setItems(response.items);
    } catch (e) {
      setError(messageOf(e));
    } finally {
      setLoading(false);
    }
  }, []);
  useEffect(() => { void load(); }, [load]);

  const decide = async (item: PendingReview, human_decision: "MATCH" | "NO_MATCH", correction?: string) => {
    if (busy) return;
    setBusy(item.match_result_id);
    setError(null);
    setNotice(null);
    try {
      const response = await api.submitHumanDecision(item.match_result_id, {
        human_decision,
        ...(correction?.trim() ? { correction: correction.trim() } : {}),
        ...(user?.name ? { reviewer: user.name } : {}),
      });
      setCompleted((previous) => [response, ...previous.filter((review) => review.review_id !== response.review_id)]);
      setNotice(
        human_decision === "MATCH" && response.linked_concord_patient_id
          ? `Decision MATCH saved. Canonical patient ID: ${response.linked_concord_patient_id}.`
          : `Decision ${human_decision} saved for ${item.match_result_id}.`
      );
      window.dispatchEvent(new Event("concord:reviews-updated"));
      await load();
    } catch (e) {
      if (e instanceof ApiError && e.status === 409) {
        setError(`${e.message} Refreshing the review queue.`);
        window.dispatchEvent(new Event("concord:reviews-updated"));
        await load();
      } else {
        setError(messageOf(e));
      }
    } finally {
      setBusy(null);
    }
  };

  const filtered = items.filter((item) => {
    const pct = item.confidence <= 1 ? item.confidence * 100 : item.confidence;
    if (riskFilter === "High Risk (<75%)" && pct >= 75) return false;
    if (riskFilter === "Medium (75-89%)" && (pct < 75 || pct >= 90)) return false;
    if (riskFilter === "High (>=90%)" && pct < 90) return false;
    const query = q.trim().toLowerCase();
    if (!query) return true;
    return `${item.match_result_id} ${item.concord_patient_id_a} ${item.concord_patient_id_b} ${item.matched_fields.join(" ")} ${item.conflicting_fields.join(" ")}`
      .toLowerCase()
      .includes(query);
  });

  const pages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const cur = Math.min(page, pages - 1);
  const slice = filtered.slice(cur * PAGE_SIZE, cur * PAGE_SIZE + PAGE_SIZE);
  const highRiskCount = items.filter((i) => (i.confidence <= 1 ? i.confidence * 100 : i.confidence) < 75).length;

  return (
    <div className="space-y-6">
      <PageHeader title="Review Queue" description="Review AI-flagged patient matches and record a human decision.">
        <Status tone={mask.revealed ? "warn" : "ok"}>
          <ShieldCheck aria-hidden className="h-3.5 w-3.5" />
          {mask.revealed ? "PII Revealed (Logged)" : "PII Masked"}
        </Status>
        <button type="button" className="btn" disabled={loading} onClick={() => void load()}>
          <RefreshCw aria-hidden className={`h-4 w-4 ${loading ? "animate-spin" : ""}`} />
          <span>{loading ? "Refreshing…" : "Refresh"}</span>
        </button>
      </PageHeader>

      <section aria-label="Review queue summary" className="grid gap-4 sm:grid-cols-3">
        <StatCard label="Pending Reviews" value={items.length} description="Awaiting human verification" icon={ClipboardCheck} />
        <StatCard
          label="High Risk (<75%)"
          value={highRiskCount}
          description="Lower-confidence matches requiring closer inspection"
          trend={highRiskCount > 0 ? "Priority" : "None"}
          trendTone={highRiskCount > 0 ? "warn" : "ok"}
        />
        <StatCard label="Reviewed This Session" value={completed.length} description="Decisions recorded in this session" />
      </section>

      {notice && <p role="status" className="rounded-xl border border-ok/30 bg-okbg p-3.5 text-sm font-medium text-ok">{notice}</p>}
      {error && <div role="alert" className="rounded-xl border border-err/30 bg-errbg p-3.5 text-sm text-err">{error}<button className="btn ml-3" onClick={() => void load()}>Retry</button></div>}

      <section className="panel overflow-hidden">
        <div className="flex flex-wrap items-center gap-3 border-b border-line bg-canvas/40 p-4">
          <div className="flex min-w-[240px] flex-1 items-center gap-2 rounded-lg border border-line bg-surf px-3 py-1.5 focus-within:border-action">
            <Search aria-hidden className="h-4 w-4 shrink-0 text-mute" />
            <input
              type="search"
              aria-label="Search review queue"
              placeholder="Search by match ID, patient ID, or field..."
              className="min-w-0 flex-1 bg-transparent text-sm text-ink placeholder:text-mute outline-none"
              value={q}
              onChange={(e) => { setQ(e.target.value); setPage(0); }}
            />
          </div>
          <label className="flex items-center gap-1.5 text-xs font-medium text-mute">
            <span>Confidence band</span>
            <select
              aria-label="Filter by confidence band"
              className="rounded-lg border border-line bg-surf px-2.5 py-1.5 text-xs font-medium text-ink"
              value={riskFilter}
              onChange={(e) => { setRiskFilter(e.target.value as (typeof RISK_FILTERS)[number]); setPage(0); }}
            >
              {RISK_FILTERS.map((f) => <option key={f} value={f}>{f}</option>)}
            </select>
          </label>
        </div>

        {loading && !items.length ? <LoadingSkeleton rows={5} /> : !loading && !error && !slice.length ? (
          <EmptyState
            title={items.length ? "No matching review cases" : "No pending reviews"}
            hint={items.length ? "Adjust your search or confidence filter." : "New AI REVIEW decisions will appear here."}
            action={items.length ? <button type="button" className="btn" onClick={() => { setQ(""); setRiskFilter("All"); setPage(0); }}>Clear filters</button> : undefined}
          />
        ) : (
          <>
            <div className="max-h-[70vh] overflow-auto"><table className="w-full text-[13px]">
              <thead><tr>{["Match Result", "Patient A", "Patient B", "AI Decision", "Confidence", "Matched Fields", "Conflicting Fields", "Reason", "Created", "Details", "Decision"].map((heading) => <th key={heading} scope="col" className="th sticky top-0 bg-surf">{heading}</th>)}</tr></thead>
              <tbody>{slice.map((item) => {
                const pct = Math.round(item.confidence <= 1 ? item.confidence * 100 : item.confidence);
                return <Fragment key={item.match_result_id}><tr className="align-top hover:bg-canvas/70">
                  <td className="td font-mono text-xs">{item.match_result_id}</td>
                  <td className="td font-mono text-xs">{item.concord_patient_id_a}</td>
                  <td className="td font-mono text-xs">{item.concord_patient_id_b}</td>
                  <td className="td"><Status tone="warn">{item.ai_decision}</Status></td>
                  <td className="td min-w-[110px]"><ConfidenceMeter value={pct} /></td>
                  <td className="td">{item.matched_fields.length ? <div className="flex flex-wrap gap-1">{item.matched_fields.map((f) => <Status key={f} tone="ok">{f}</Status>)}</div> : <span className="text-xs text-mute">None</span>}</td>
                  <td className="td">{item.conflicting_fields.length ? <div className="flex flex-wrap gap-1">{item.conflicting_fields.map((f) => <Status key={f} tone="err">{f}</Status>)}</div> : <span className="text-xs text-mute">None</span>}</td>
                  <td className="td max-w-[220px]">{item.reason ? mask.revealed ? item.reason : "Hidden while patient privacy masking is active." : "No reason provided"}</td>
                  <td className="td whitespace-nowrap text-xs text-mute">{new Date(item.created_at).toLocaleString()}</td>
                  <td className="td"><button className="btn whitespace-nowrap px-2.5 py-1 text-xs" aria-expanded={expandedId === item.match_result_id} onClick={() => setExpandedId(expandedId === item.match_result_id ? null : item.match_result_id)}>{expandedId === item.match_result_id ? "Hide" : "Compare"}</button></td>
                  <td className="td whitespace-nowrap"><div className="flex gap-1.5">
                    <button className="btn btn-primary px-2.5 py-1 text-xs" disabled={busy !== null} onClick={() => { setCorrectionNote(""); setConfirmAction({ item, decision: "MATCH" }); }}>{busy === item.match_result_id ? "Saving…" : "Confirm"}</button>
                    <button className="btn btn-danger px-2.5 py-1 text-xs" disabled={busy !== null} onClick={() => { setCorrectionNote(""); setConfirmAction({ item, decision: "NO_MATCH" }); }}>Reject</button>
                  </div></td>
                </tr>{expandedId === item.match_result_id && <tr><td className="td bg-canvas" colSpan={11}><PatientReviewComparison item={item} /></td></tr>}</Fragment>;
              })}</tbody>
            </table></div>
            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-line bg-canvas/30 px-4 py-3 text-xs text-mute">
              <span>Showing <strong>{cur * PAGE_SIZE + 1}</strong>–<strong>{cur * PAGE_SIZE + slice.length}</strong> of <strong>{filtered.length}</strong> pending reviews</span>
              <div className="flex items-center gap-2">
                <button type="button" className="btn px-3 py-1 text-xs" disabled={cur === 0} onClick={() => setPage(cur - 1)}>Previous</button>
                <span className="px-1 font-medium text-ink">Page {cur + 1} of {pages}</span>
                <button type="button" className="btn px-3 py-1 text-xs" disabled={cur >= pages - 1} onClick={() => setPage(cur + 1)}>Next</button>
              </div>
            </div>
          </>
        )}
      </section>
      {!!completed.length && <section className="panel animate-fade-in p-5">
        <h2 className="text-sm font-semibold text-ink">Recently Reviewed</h2>
        <p className="mt-1 text-xs text-mute">Submit or retrieve feedback using the review ID returned by the decision API.</p>
        <div className="mt-3 space-y-3">{completed.map((review) => <article key={review.review_id} className="rounded-xl border border-line p-3.5">
          <p className="text-sm"><b>{review.human_decision}</b> · Match result <span className="font-mono">{review.match_result_id}</span></p>
          <p className="text-xs text-mute">Review ID: <span className="font-mono">{review.review_id}</span>{review.linked_concord_patient_id && <> · Linked patient: <span className="font-mono">{review.linked_concord_patient_id}</span></>}{review.reviewed_at && ` · ${new Date(review.reviewed_at).toLocaleString()}`}</p>
          <FeedbackPanel reviewId={review.review_id} />
        </article>)}</div>
      </section>}
      <Modal
        open={confirmAction !== null}
        title={confirmAction?.decision === "MATCH" ? "Confirm patient match?" : "Reject patient match?"}
        onClose={() => setConfirmAction(null)}
        footer={
          <>
            <button className="btn" onClick={() => setConfirmAction(null)}>Cancel</button>
            <button
              className={confirmAction?.decision === "MATCH" ? "btn btn-primary" : "btn btn-danger"}
              disabled={busy !== null}
              onClick={() => {
                if (!confirmAction) return;
                const { item, decision } = confirmAction;
                const note = correctionNote;
                setConfirmAction(null);
                void decide(item, decision, note);
              }}
            >
              {confirmAction?.decision === "MATCH" ? "Confirm MATCH" : "Confirm NO_MATCH"}
            </button>
          </>
        }
      >
        {confirmAction && (
          <>
            <p className="text-sm text-mute">
              {confirmAction.decision === "MATCH"
                ? "Confirming MATCH will link these two hospital source records under one canonical Concord patient identity."
                : "Confirming NO_MATCH keeps these two patient records separate."}
            </p>
            <label className="block text-xs text-mute">
              Reviewer note / correction (optional)
              <textarea
                className="field mt-1"
                rows={2}
                value={correctionNote}
                onChange={(e) => setCorrectionNote(e.target.value)}
                placeholder="Optional clinical verification note"
              />
            </label>
          </>
        )}
      </Modal>
    </div>
  );
}

export default function ReviewPage() {
  return isMock ? <DemoReviewPage /> : <LiveReviewPage />;
}
