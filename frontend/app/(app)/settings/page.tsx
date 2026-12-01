"use client";
import { useCallback, useEffect, useMemo, useState } from "react";
import clsx from "clsx";
import { Info, Lock, ShieldCheck, Sliders, UserCog, User as UserIcon } from "lucide-react";
import { PageHeader } from "@/components/layout/PageHeader";
import { ErrorState } from "@/components/ui/EmptyState";
import { LoadingSkeleton } from "@/components/ui/LoadingSkeleton";
import { Modal } from "@/components/ui/Modal";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { OutcomeChip } from "@/components/healthcare/Case";
import { UserManagementSection } from "@/components/settings/UserManagementSection";
import { api, ApiError, isMock } from "@/lib/api";
import { DEFAULT_THRESHOLDS } from "@/lib/mock";
import { countOutcomes, POP, outcomeOf } from "@/lib/similarity";
import { useStore } from "@/lib/store";
import type { Outcome, Thresholds } from "@/lib/types";

const SECTIONS = [
  { id: "Account", label: "Account Settings", icon: UserIcon },
  { id: "User management", label: "User Management", icon: UserCog, adminOnly: true },
  { id: "Decision thresholds", label: "System Configuration", icon: Sliders },
  { id: "Privacy & Security", label: "Privacy & Security", icon: ShieldCheck },
  { id: "Application", label: "Application Info", icon: Info },
] as const;

type SectionId = (typeof SECTIONS)[number]["id"];
const LABELS: [keyof Thresholds, string, number, number, string][] = [
  ["match", "Auto-match from", 50, 99, "At or above this, with no conflicting field, a case is matched automatically."],
  ["reject", "Auto-reject below", 5, 89, "Below this, a case is rejected automatically. Everything between goes to human review."],
  ["term", "Terminology ready from", 50, 99, "Mappings at or above this can be approved in bulk."],
];

const toPct = (t: Thresholds): Thresholds => ({
  match: t.match <= 1 ? Math.round(t.match * 100) : Math.round(t.match),
  reject: t.reject <= 1 ? Math.round(t.reject * 100) : Math.round(t.reject),
  term: t.term <= 1 ? Math.round(t.term * 100) : Math.round(t.term),
});

export default function SettingsPage() {
  const s = useStore();
  const [sec, setSec] = useState<SectionId>("Account");
  const admin = s.user?.role === "Administrator";
  const [liveThresholds, setLiveThresholds] = useState<Thresholds>(DEFAULT_THRESHOLDS);
  const [d, setD] = useState<Thresholds>(isMock ? s.thresholds : DEFAULT_THRESHOLDS);
  const [loading, setLoading] = useState(!isMock);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [ask, setAsk] = useState(false), [note, setNote] = useState("");

  const activeThresholds = isMock ? s.thresholds : liveThresholds;

  const loadThresholds = useCallback(async () => {
    if (isMock) return;
    setLoading(true);
    setError(null);
    try {
      const t = toPct(await api.getThresholds());
      setLiveThresholds(t);
      setD(t);
    } catch (e) {
      setError(e instanceof ApiError ? e.message : "Unable to load thresholds.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadThresholds();
  }, [loadThresholds]);

  const a = useMemo(() => countOutcomes(activeThresholds), [activeThresholds]);
  const b = useMemo(() => countOutcomes(d), [d]);
  const moved = POP.filter((p) => outcomeOf(p[0], p[1], activeThresholds) !== outcomeOf(p[0], p[1], d)).length;
  const changed = (["match", "reject", "term"] as const).some((k) => d[k] !== activeThresholds[k]);

  const set = (k: keyof Thresholds, v: number) => setD((o) => {
    const n = { ...o, [k]: v };
    if (k === "match" && n.reject > v - 10) n.reject = v - 10;
    if (k === "reject" && v > n.match - 10) n.reject = n.match - 10;
    return n;
  });

  const apply = () => {
    const t = d, n = note.trim();
    setAsk(false);
    setNote("");
    if (isMock) {
      s.stepUp("change decision thresholds", () => s.setThresholds(t, n), true);
      return;
    }
    s.stepUp("change decision thresholds", async () => {
      setSaving(true);
      setError(null);
      try {
        await api.saveThresholds({ match: t.match / 100, reject: t.reject / 100, term: t.term / 100 }, n);
        setLiveThresholds(t);
        s.notify("Thresholds saved to backend.");
      } catch (e) {
        setError(e instanceof ApiError ? e.message : "Unable to update thresholds.");
      } finally {
        setSaving(false);
      }
    }, true);
  };

  const activeSection = SECTIONS.find((x) => x.id === sec) ?? SECTIONS[0];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Settings"
        description="Account profile, administrator user management, system thresholds, and privacy controls."
      >
        {s.user?.role && <StatusBadge tone="info">{s.user.role}</StatusBadge>}
      </PageHeader>

      <div className="grid gap-6 md:grid-cols-[230px_1fr]">
        <nav aria-label="Settings sections" className="panel h-fit p-2">
          {SECTIONS.filter((x) => !("adminOnly" in x && x.adminOnly) || admin).map((x) => {
            const Icon = x.icon;
            const active = x.id === sec;
            return (
              <button
                key={x.id}
                type="button"
                aria-current={active ? "page" : undefined}
                onClick={() => setSec(x.id)}
                className={clsx(
                  "flex w-full items-center gap-2.5 rounded-lg border-l-[3px] px-3 py-2.5 text-left text-sm transition-colors",
                  active
                    ? "border-accent bg-canvas font-semibold text-ink"
                    : "border-transparent text-mute hover:bg-canvas/70 hover:text-ink"
                )}
              >
                <Icon aria-hidden className={clsx("h-4 w-4 shrink-0", active ? "text-accent" : "text-mute")} />
                <span>{x.label}</span>
              </button>
            );
          })}
        </nav>

        <section className="panel animate-fade-in overflow-hidden">
          <div className="border-b border-line bg-canvas/40 px-5 py-3.5">
            <h2 className="text-sm font-semibold text-ink">{activeSection.label}</h2>
          </div>

          {sec === "Account" && (
            <div className="space-y-4 p-5">
              <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-3 text-sm">
                <dt className="text-mute">Name</dt>
                <dd className="font-semibold text-ink">{s.user?.name ?? "—"}</dd>
                <dt className="text-mute">Email</dt>
                <dd className="font-mono text-xs text-ink">{s.user?.email ?? "—"}</dd>
                <dt className="text-mute">Assigned Role</dt>
                <dd>
                  <StatusBadge tone="info">{s.user?.role ?? "Unknown"}</StatusBadge>
                </dd>
                <dt className="text-mute">Account Status</dt>
                <dd>
                  <StatusBadge tone="ok">Active</StatusBadge>
                </dd>
              </dl>
              <p className="border-t border-line pt-3 text-xs text-mute">
                Role assignments and account status are enforced by the FastAPI backend and PostgreSQL.
              </p>
            </div>
          )}

          {sec === "Decision thresholds" && (
            loading ? <LoadingSkeleton rows={5} /> : error ? <ErrorState message={error} onRetry={() => void loadThresholds()} /> : (
              <div className="p-5">
                {!admin && <p role="status" className="mb-3 rounded-xl bg-infobg p-3 text-xs text-info">Changing thresholds requires the Administrator role. The backend enforces this.</p>}
                <p className="mb-3 text-sm text-mute">Thresholds decide what the AI can do alone. A case with a conflicting field is never auto-matched.</p>
                {LABELS.map(([k, l, mn, mx, h]) => (
                  <label key={k} className="grid grid-cols-[minmax(120px,170px)_1fr_52px] items-center gap-3 py-2">
                    <span>{l}<small className="block text-mute">{h}</small></span>
                    <input type="range" min={mn} max={mx} value={d[k]} disabled={!admin || saving} onChange={(e) => set(k, +e.target.value)} aria-label={l} />
                    <output className="text-right font-semibold">{d[k]}%</output>
                  </label>
                ))}
                <table className="mt-4 w-full text-[13px]">
                  <thead><tr><th className="th">Outcome</th><th className="th">Now</th><th className="th">With draft</th><th className="th">Change</th></tr></thead>
                  <tbody>{(["MATCH", "REVIEW", "NO_MATCH"] as Outcome[]).map((o) => <tr key={o}><td className="td"><OutcomeChip o={o} /></td><td className="td">{a[o]}</td><td className="td">{b[o]}</td><td className="td">{b[o] - a[o] > 0 ? "+" : ""}{b[o] - a[o]}</td></tr>)}</tbody>
                </table>
                <p className="mt-2 text-xs text-mute">{moved} of {POP.length} sample cases would change outcome (illustrative simulation). Open cases are not changed.</p>
                {d.match < 85 && <p role="alert" className="mt-2 rounded-xl bg-errbg p-3 text-xs text-err">A match threshold below 85% raises the risk of linking two different patients. Ask a clinical lead to approve this change.</p>}
                <div className="mt-4 flex gap-2">
                  <button className="btn" disabled={!admin || saving} onClick={() => setD(DEFAULT_THRESHOLDS)}>Reset to defaults</button>
                  <span className="flex-1" />
                  <button className="btn btn-primary" disabled={!admin || !changed || saving} onClick={() => setAsk(true)}>{saving ? "Saving…" : "Apply thresholds"}</button>
                </div>
              </div>
            )
          )}

          {sec === "User management" && admin && (
            <div className="p-5">
              <UserManagementSection currentUserEmail={s.user?.email} />
            </div>
          )}

          {sec === "Privacy & Security" && (
            <div className="space-y-5 p-5">
              <div>
                <h3 className="text-sm font-semibold text-ink">Session &amp; Authentication</h3>
                <p className="mt-1 text-xs text-mute">
                  Idle timeout: {s.idleMinutes} min. Step-up verification is required for unlinking and threshold changes.
                </p>
                <div className="mt-3 flex flex-wrap items-end gap-3">
                  <label className="text-xs font-medium text-mute">
                    Idle timeout
                    <select
                      className="field mt-1 max-w-xs"
                      disabled={!admin}
                      value={s.idleMinutes}
                      onChange={(e) => s.setIdleMinutes(+e.target.value)}
                    >
                      {[1, 5, 15, 30].map((m) => (
                        <option key={m} value={m}>{m} min</option>
                      ))}
                    </select>
                  </label>
                  <button type="button" className="btn" onClick={() => s.lock("manual lock")}>
                    <Lock aria-hidden className="h-3.5 w-3.5" />
                    <span>Lock session now</span>
                  </button>
                </div>
              </div>

              <div className="border-t border-line pt-4">
                <h3 className="text-sm font-semibold text-ink">PII Masking &amp; Audit Policy</h3>
                <p className="mt-1 text-xs text-mute">
                  Enforced by backend security policy. Current state:{" "}
                  <strong>{s.revealed ? "Temporarily Revealed (Logged)" : "Masked"}</strong>.
                </p>
                <div className="mt-2 space-y-1.5 text-sm">
                  {[
                    "Mask patient identifiers by default",
                    "Require a reason before revealing details",
                    "Log every reveal and decision in tamper-evident audit trail",
                  ].map((t) => (
                    <label key={t} className="flex items-center gap-2 py-1 text-ink">
                      <input type="checkbox" checked disabled /> {t}
                    </label>
                  ))}
                </div>
              </div>
            </div>
          )}

          {sec === "Application" && (
            <div className="space-y-3 p-5 text-sm">
              <dl className="grid grid-cols-[auto_1fr] gap-x-6 gap-y-2.5">
                <dt className="text-mute">Platform</dt>
                <dd className="font-semibold text-ink">CONCORD Healthcare Interoperability Platform</dd>
                <dt className="text-mute">Frontend Version</dt>
                <dd className="font-mono text-xs text-ink">0.2.0</dd>
                <dt className="text-mute">Standards</dt>
                <dd className="text-ink">HL7 FHIR R4 · HAPI FHIR · LangGraph Identity Resolution</dd>
                <dt className="text-mute">Authorization</dt>
                <dd className="text-ink">JWT + Four-Role RBAC (Administrator, Clinical Reviewer, Interoperability Operator, Auditor)</dd>
              </dl>
            </div>
          )}
        </section>
      </div>
      <Modal open={ask} title="Apply new thresholds?" onClose={() => setAsk(false)} footer={<><button className="btn" onClick={() => setAsk(false)}>Cancel</button><button className="btn btn-primary" disabled={!note.trim()} onClick={apply}>Apply thresholds</button></>}>
        <p className="text-mute">Match from {activeThresholds.match}% to {d.match}%, reject below {activeThresholds.reject}% to {d.reject}%, terminology from {activeThresholds.term}% to {d.term}%. This changes how new analyses are decided.</p>
        <label className="block text-mute">Reason (required)<textarea className="field" rows={2} value={note} onChange={(e) => setNote(e.target.value)} /></label>
      </Modal>
    </div>
  );
}
