"use client";
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import { api, ApiError, getAuthToken, getCurrentUser, isMock, login as authenticate, logout } from "./api";
import { DEFAULT_THRESHOLDS } from "./mock";
import { maskField, maskName, maskDob } from "./mask";
import { demoScore, fieldState } from "./similarity";
import type { AuditCategory, AuditEvent, CaseStatus, Decision, FieldLabel, ResolutionCase, Role, SessionInfo, Thresholds, User } from "./types";

export const THEMES = [
  { id: "teal", label: "Teal (current)" }, { id: "navy", label: "Navy and emerald" }, { id: "slate", label: "Slate and cobalt" },
  { id: "paper", label: "Warm paper" }, { id: "graphite", label: "Graphite and amber" }, { id: "ocean", label: "Ocean blue" },
  { id: "sage", label: "Sage and charcoal" }, { id: "burgundy", label: "Burgundy and stone" }, { id: "plum", label: "Plum and lilac" },
  { id: "night", label: "Night ops (dark)", dark: true }, { id: "midnight", label: "Midnight blue (dark)", dark: true },
] as const;
const REVEAL_MS = 5 * 60_000, GRACE_MS = 10 * 60_000, MAX_FAILS = 5;
const hm = () => new Date().toTimeString().slice(0, 5);
const nowS = () => new Date().toISOString().slice(0, 16).replace("T", " ");
const SEED: AuditEvent[] = [
  { id: "seed-1", timestamp: "2026-10-07 09:20", user: "operator.1", action: "Exchange sent", resource: "EX-9021", result: "Success", category: "Exchange", session: "sess-91bc" },
  { id: "seed-2", timestamp: "2026-10-07 09:05", user: "operator.1", action: "Ingestion completed", resource: "hospital_a_adt.csv", result: "Success", category: "Record change", session: "sess-91bc" },
  { id: "seed-3", timestamp: "2026-10-07 08:40", user: "auditor.2", action: "Opened patient record", resource: "Patient CP-40114", result: "Denied", category: "Access", session: "sess-c013" },
];
interface Toast { msg: string; undo?: () => void }
interface StepReq { label: string; strict: boolean; run: () => void }
export interface Store {
  user: User | null; authReady: boolean; accountLocked: boolean; locked: boolean; idleLeft: number | null; idleMinutes: number;
  cases: ResolutionCase[]; sessions: SessionInfo[]; audit: AuditEvent[]; thresholds: Thresholds; loading: boolean; error: string | null; reload: () => void;
  revealed: boolean; revealLeft: number; reveal: (reason: string) => void; hide: () => void;
  toast: Toast | null; notify: (msg: string, undo?: () => void) => void; dismissToast: () => void;
  stepReq: StepReq | null; stepUp: (label: string, run: () => void, strict?: boolean) => void; resolveStep: (ok: boolean) => number; cancelStep: () => void;
  signIn: (email: string, password: string, role: Role) => Promise<string | null>; signOut: () => void; lock: (why?: string) => void; unlock: (password: string) => string | null; touch: () => void;
  decide: (id: string, status: Decision, note: string) => void; correct: (id: string, idx: number, side: "a" | "b", value: string, note: string) => void;
  rerun: (id: string) => void; spot: (id: string) => void; flag: (id: string) => void;
  setThresholds: (t: Thresholds, note: string) => void; setIdleMinutes: (m: number) => void; revokeSessions: (ids: string[]) => void;
  addAudit: (action: string, resource: string, category: AuditCategory, result?: AuditEvent["result"]) => void;
  theme: string; setTheme: (t: string) => void;
}
const Ctx = createContext<Store | null>(null);
export function useStore(): Store { const s = useContext(Ctx); if (!s) throw new Error("useStore outside provider"); return s; }

export function AppStoreProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [authReady, setAuthReady] = useState(false);
  const [accountLocked, setAccountLocked] = useState(false);
  const [locked, setLocked] = useState(false);
  const [cases, setCases] = useState<ResolutionCase[]>([]);
  const [sessions, setSessions] = useState<SessionInfo[]>([]);
  const [audit, setAudit] = useState<AuditEvent[]>(SEED);
  const [thresholds, setTh] = useState<Thresholds>(DEFAULT_THRESHOLDS);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [revealUntil, setRevealUntil] = useState(0);
  const [now, setNow] = useState(() => Date.now());
  const [toast, setToast] = useState<Toast | null>(null);
  const [stepReq, setStepReq] = useState<StepReq | null>(null);
  const [idleMinutes, setIdleMin] = useState(15);
  const [theme, setThemeState] = useState("teal");
  const ref = useRef({ user, locked, cases, audit, revealUntil, idleMinutes, stepReq, thresholds });
  ref.current = { user, locked, cases, audit, revealUntil, idleMinutes, stepReq, thresholds };
  const lastActive = useRef(Date.now()), lastAuth = useRef(0), fails = useRef(0), seq = useRef(0), toastTimer = useRef<ReturnType<typeof setTimeout>>();

  const mkAudit = useCallback((action: string, resource: string, category: AuditCategory, result: AuditEvent["result"] = "Success"): AuditEvent => ({
    id: `a-${++seq.current}-${Date.now()}`, timestamp: nowS(), user: (ref.current.user?.name ?? "user").toLowerCase().replace(/\s+/g, "."), action, resource, result, category, session: "sess-demo" }), []);
  const addAudit = useCallback((a: string, r: string, c: AuditCategory, res: AuditEvent["result"] = "Success") => setAudit((x) => [mkAudit(a, r, c, res), ...x]), [mkAudit]);
  const dismissToast = useCallback(() => setToast(null), []);
  const notify = useCallback((msg: string, undo?: () => void) => { clearTimeout(toastTimer.current); setToast({ msg, undo }); toastTimer.current = setTimeout(() => setToast(null), 8000); }, []);

  const doSignOut = useCallback(() => {
    logout();
    setAudit((x) => [mkAudit("Signed out", "", "Access"), ...x]);
    setUser(null); setLocked(false); setRevealUntil(0); setStepReq(null); setToast(null); setCases([]); setSessions([]); setError(null);
  }, [mkAudit]);
  const fail = useCallback((e: unknown) => {
    if (e instanceof ApiError && e.status === 401) { doSignOut(); return; }
    notify(e instanceof ApiError && e.status === 403 ? "Access denied. Your role does not allow this action." : "Could not save. Please try again.");
  }, [doSignOut, notify]);

  const load = useCallback(() => {
    if (!isMock) {
      setCases([]);
      setSessions([]);
      setLoading(false);
      setError(null);
      return;
    }
    setLoading(true); setError(null);
    Promise.all([api.listCases(), api.listSessions()]).then(([c, s]) => { setCases(c); setSessions(s); }).catch((e) => {
      if (e instanceof ApiError && e.status === 401) doSignOut(); else setError("Unable to load cases. Check the connection and try again.");
    }).finally(() => setLoading(false));
  }, [doSignOut]);
  useEffect(() => { if (user) load(); }, [user, load]);
  useEffect(() => {
    const handleUnauthorized = () => doSignOut();
    window.addEventListener("concord:unauthorized", handleUnauthorized);
    if (isMock || !getAuthToken()) {
      setUser(null);
      setAuthReady(true);
    } else {
      getCurrentUser()
        .then((authUser) => {
          if (authUser.is_active === false) {
            logout();
            setUser(null);
            setError("Your account is inactive. Contact an administrator.");
            return;
          }
          const name = authUser.email.split("@")[0].replace(/[._]/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()) || "User";
          const role: Role = authUser.role ?? (authUser.is_admin ? "Administrator" : "Clinical Reviewer");
          setUser({ name, email: authUser.email, role });
        })
        .catch((e: unknown) => {
          logout();
          setUser(null);
          if (!(e instanceof ApiError && e.status === 401)) {
            setError(e instanceof Error ? e.message : "Unable to validate the saved session.");
          }
        })
        .finally(() => setAuthReady(true));
    }
    return () => window.removeEventListener("concord:unauthorized", handleUnauthorized);
  }, [doSignOut]);

  const lock = useCallback((why = "manual lock") => {
    if (!ref.current.user || ref.current.locked) return;
    setLocked(true); setRevealUntil(0); setStepReq(null); setToast(null); addAudit("Session locked", why, "Access");
  }, [addAudit]);
  useEffect(() => {
    const id = setInterval(() => {
      const t = Date.now(); setNow(t); const r = ref.current;
      if (!r.user) return;
      if (r.revealUntil && t >= r.revealUntil) { setRevealUntil(0); addAudit("Patient data hidden", "time limit reached", "Access"); }
      if (!r.locked && t - lastActive.current >= r.idleMinutes * 60_000) lock("inactivity");
    }, 1000);
    return () => clearInterval(id);
  }, [addAudit, lock]);
  const touch = useCallback(() => { if (!ref.current.locked) lastActive.current = Date.now(); }, []);
  useEffect(() => {
    const ev = ["mousemove", "keydown", "click", "touchstart", "scroll"] as const;
    ev.forEach((e) => window.addEventListener(e, touch, { passive: true, capture: true }));
    return () => ev.forEach((e) => window.removeEventListener(e, touch, { capture: true }));
  }, [touch]);

  useEffect(() => { try { const t = localStorage.getItem("concord-theme"); if (t) setThemeState(t); } catch { /* ignore */ } }, []);
  const setTheme = useCallback((t: string) => { setThemeState(t); try { localStorage.setItem("concord-theme", t); } catch { /* ignore */ } }, []);
  useEffect(() => {
    const el = document.documentElement, th = THEMES.find((x) => x.id === theme);
    if (!th || th.id === "teal") { el.removeAttribute("data-pal"); el.removeAttribute("data-theme"); } else { el.setAttribute("data-pal", th.id); if ("dark" in th && th.dark) el.setAttribute("data-theme", "dark"); else el.removeAttribute("data-theme"); }
  }, [theme]);

  const idleLimit = idleMinutes * 60_000, idleRem = idleLimit - (now - lastActive.current);
  const idleLeft = user && !locked && idleRem <= Math.min(60_000, idleLimit / 2) ? Math.max(0, Math.ceil(idleRem / 1000)) : null;
  const revealed = revealUntil > now, revealLeft = Math.max(0, Math.round((revealUntil - now) / 1000));

  const commit = useCallback((msg: string, nextCases: ResolutionCase[], ev: AuditEvent[], remote: () => Promise<unknown>, undoable = true) => {
    const prevC = ref.current.cases, ids = new Set(ev.map((e) => e.id));
    // Functional updates so audit entries added in the same tick (e.g. a re-authentication) are never lost.
    setCases(nextCases); setAudit((x) => [...ev, ...x]);
    const revert = () => { setCases(prevC); setAudit((x) => x.filter((a) => !ids.has(a.id))); };
    remote().catch((e) => { revert(); fail(e); });
    notify(msg, undoable ? revert : undefined); // NOTE: real mode needs a server-side revert endpoint
  }, [fail, notify]);
  const edit = (id: string, fn: (c: ResolutionCase) => ResolutionCase) => ref.current.cases.map((c) => (c.id === id ? fn(c) : c));
  const who = () => ref.current.user?.name ?? "user";

  const value: Store = useMemo(() => ({
    user, authReady, accountLocked, locked, idleLeft, idleMinutes, cases, sessions, audit, thresholds, loading, error, reload: load,
    revealed, revealLeft, toast, notify, dismissToast, stepReq, theme, setTheme, touch, lock, addAudit,
    reveal: (reason) => { setRevealUntil(Date.now() + REVEAL_MS); addAudit("Patient data revealed", reason, "Access"); },
    hide: () => { setRevealUntil(0); addAudit("Patient data hidden", "manual", "Access"); },
    stepUp: (label, run, strict = false) => { if (!strict && Date.now() - lastAuth.current < GRACE_MS) { run(); return; } setStepReq({ label, strict, run }); },
    cancelStep: () => setStepReq(null),
    resolveStep: (ok) => {
      if (!ok) { fails.current++; if (fails.current >= MAX_FAILS) { addAudit("Account locked", "5 failed verification attempts", "Access", "Failed"); setAccountLocked(true); setStepReq(null); doSignOut(); return 0; } return MAX_FAILS - fails.current; }
      fails.current = 0; lastAuth.current = Date.now(); const r = ref.current.stepReq; addAudit("Re-authenticated", `To ${r?.label ?? "continue"}`, "Access"); setStepReq(null); r?.run(); return MAX_FAILS;
    },
    signIn: async (email, password, role) => {
      if (accountLocked) return "Account locked after repeated failed attempts. Contact your administrator.";
      if (!email.trim() || !password) return "Enter your email and password.";
      const nm = email.split("@")[0].replace(/[._]/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()) || "User";
      if (!isMock) {
        try {
          const authUser = await authenticate(email.trim(), password);
          if (authUser.is_active === false) {
            logout();
            return "Your account is inactive. Contact an administrator.";
          }
          const liveUser: User = {
            name: authUser.email.split("@")[0].replace(/[._]/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()) || "User",
            email: authUser.email,
            role: authUser.role ?? (authUser.is_admin ? "Administrator" : "Clinical Reviewer"),
          };
          lastAuth.current = Date.now(); lastActive.current = Date.now(); fails.current = 0;
          setUser(liveUser); ref.current.user = liveUser; setAuthReady(true);
          setAudit((x) => [mkAudit("Signed in", `Role ${liveUser.role}`, "Access"), ...x]);
          return null;
        } catch (e) {
          return e instanceof Error ? e.message : "Unable to sign in.";
        }
      }
      lastAuth.current = Date.now(); lastActive.current = Date.now(); fails.current = 0;
      setUser({ name: nm, email: email.trim(), role }); ref.current.user = { name: nm, email: email.trim(), role };
      setAudit((x) => [mkAudit("Signed in", `Role ${role}`, "Access"), ...x]); return null;
    },
    signOut: doSignOut,
    unlock: (pw) => { if (!pw.trim()) return "Enter your password to continue."; setLocked(false); lastActive.current = Date.now(); lastAuth.current = Date.now(); addAudit("Session unlocked", "", "Access"); return null; },
    decide: (id, status, note) => {
      if (!isMock) { notify("Use the live review queue for human decisions."); return; }
      const c = ref.current.cases.find((x) => x.id === id); if (!c) return;
      const L: Record<Decision, string> = { Open: "Reopened", Pending: "Kept pending", Escalated: "Escalated", Confirmed: "Match confirmed", Rejected: "Match rejected", Unlinked: "Match unlinked" };
      commit(`${id}: ${status.toLowerCase()}.`, edit(id, (x) => ({ ...x, status, log: [...x.log, { at: hm(), text: `${L[status]} by ${who()}${note ? ". " + note : ""}` }] })),
        [mkAudit(L[status], `${id} ${c.patientAId} / ${c.patientBId}`, "Match approval")], () => api.decide(id, status, note));
    },
    correct: (id, idx, side, v, note) => {
      if (!isMock) { notify("Record corrections are not available through the confirmed backend API."); return; }
      const c = ref.current.cases.find((x) => x.id === id); if (!c) return; const f = c.fields[idx];
      commit("Correction saved. Re-run the analysis.", edit(id, (x) => ({ ...x, stale: true,
        fields: x.fields.map((y, i) => (i === idx ? { ...y, [side]: v, state: fieldState(y.label, side === "a" ? v : y.a, side === "b" ? v : y.b) } : y)),
        log: [...x.log, { at: hm(), text: `Corrected ${f.label} in Hospital ${side === "a" ? "A" : "B"} (value changed). ${note}` }] })),
        [mkAudit("Record corrected", `${id} ${f.label}`, "Record change")], () => api.correctField(id, f.label, side, v, note));
    },
    rerun: (id) => { const c = ref.current.cases.find((x) => x.id === id); if (!c) return; const s = demoScore(c.fields);
      commit(`Analysis re-run: ${s}%.`, edit(id, (x) => ({ ...x, confidence: s, stale: false, log: [...x.log, { at: hm(), text: `AI-assisted analysis re-run (demo scoring): ${s}%` }] })), [mkAudit("Analysis re-run", id, "Record change")], () => Promise.resolve(), false); },
    spot: (id) => commit("Spot check recorded.", edit(id, (x) => ({ ...x, log: [...x.log, { at: hm(), text: `Spot check passed by ${who()}` }] })), [mkAudit("Spot check passed", id, "Review decision")], () => Promise.resolve(), false),
    flag: (id) => commit(`${id} moved to Needs review.`, edit(id, (x) => ({ ...x, auto: undefined, status: "Open" as CaseStatus, priority: "Medium", reviewer: "Unassigned", log: [...x.log, { at: hm(), text: `Flagged for review by ${who()}` }] })), [mkAudit("Case flagged for review", id, "Review decision")], () => Promise.resolve()),
    setThresholds: (t, note) => { if (!isMock) { notify("Threshold updates are not available through the confirmed backend API."); return; } const o = ref.current.thresholds; setTh(t); setAudit((x) => [mkAudit("Thresholds changed", `match ${o.match}% to ${t.match}%, reject ${o.reject}% to ${t.reject}%, terminology ${o.term}% to ${t.term}%. ${note}`, "Configuration"), ...x]);
      api.saveThresholds(t, note).catch((e) => { setTh(o); fail(e); }); notify("Thresholds applied. New analyses use them.", () => setTh(o)); },
    setIdleMinutes: (m) => { if (ref.current.user?.role !== "Administrator") return; setIdleMin(m); addAudit("Idle timeout changed", `${m} min`, "Configuration"); },
    revokeSessions: (ids) => { if (!isMock) { notify("Session revocation is not available through the confirmed backend API."); return; } const gone = sessions.filter((s) => ids.includes(s.id)); setSessions((x) => x.filter((s) => !ids.includes(s.id)));
      gone.forEach((g) => { addAudit("Session revoked", `${g.device} (${g.network})`, "Access"); api.revokeSession(g.id).catch(fail); }); notify(gone.length > 1 ? "Other sessions signed out." : "Session revoked."); },
  }), [user, authReady, accountLocked, locked, idleLeft, idleMinutes, cases, sessions, audit, thresholds, loading, error, load, revealed, revealLeft, toast, notify, dismissToast, stepReq, theme, setTheme, touch, lock, addAudit, commit, mkAudit, doSignOut, fail]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

/** Masking helpers: sensitive values are masked unless the user revealed them with a reason. */
export function useMask() {
  const { revealed } = useStore();
  const show = (v: string | null | undefined) => (v && v.trim() ? v : "—");
  return useMemo(
    () => ({
      revealed,
      field: (l: FieldLabel, v: string | null | undefined) => (revealed ? show(v) : maskField(l, v)),
      name: (v: string | null | undefined) => (revealed ? show(v) : maskName(v)),
      dob: (v: string | null | undefined) => (revealed ? show(v) : maskDob(v)),
    }),
    [revealed]
  );
}
