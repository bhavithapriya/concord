"use client";
import { useCallback, useEffect, useState } from "react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Modal } from "@/components/ui/Modal";
import { Skeleton } from "@/components/ui/Skeleton";
import { Status } from "@/components/ui/Status";
import { api, ApiError, isMock } from "@/lib/api";
import { useStore } from "@/lib/store";
import type { AuditEvent } from "@/lib/types";

const EVENTS = ["Signed in", "Signed out", "Re-authenticated", "Session locked", "Session unlocked", "Patient data revealed", "Patient data hidden", "Session revoked", "Account locked", "Thresholds changed", "Thresholds updated", "Idle timeout changed"];
const ACTIVE = ["Patient details masked by default", "Reveal needs a reason, lasts 5 minutes, and is logged", "Password and code check before unlinking and threshold changes", "Idle warning, then lock", "Every sign-in, reveal and decision is logged", "Values are rendered as text, never HTML", "Watermark with user and time", "Security headers and a content security policy (next.config.mjs)"];
const BACKEND = ["JWT bearer authentication with Argon2id password hashing", "Role checks on every request, not just hidden buttons", "Masking and reveal enforced in the API, not the browser", "Per-hospital data isolation and encryption in transit and at rest", "Tamper-evident hash-chained audit logs", "Private HAPI FHIR behind FastAPI only", "Uploads checked and parsed on the server"];

export default function SecurityPage() {
  const s = useStore();
  const [ask, setAsk] = useState<string[] | null>(null);
  const [liveEvents, setLiveEvents] = useState<AuditEvent[]>([]);
  const [loadingEvents, setLoadingEvents] = useState(!isMock);
  const [eventsError, setEventsError] = useState<string | null>(null);

  const loadLiveEvents = useCallback(async () => {
    if (isMock || s.user?.role !== "Administrator") {
      setLoadingEvents(false);
      return;
    }
    setLoadingEvents(true);
    setEventsError(null);
    try {
      const events = await api.listAuditEvents(undefined, undefined, 50);
      setLiveEvents(events.filter((a) => EVENTS.includes(a.action) || a.category === "Access" || a.category === "Configuration").slice(0, 12));
    } catch (e) {
      setEventsError(e instanceof ApiError ? e.message : "Unable to load security events.");
    } finally {
      setLoadingEvents(false);
    }
  }, [s.user?.role]);

  useEffect(() => {
    void loadLiveEvents();
  }, [loadLiveEvents]);

  const others = s.sessions.filter((x) => !x.current).map((x) => x.id);
  const ev = isMock ? s.audit.filter((a) => EVENTS.includes(a.action)).slice(0, 12) : liveEvents;
  const go = () => { const ids = ask ?? []; setAsk(null); s.stepUp("revoke a session", () => s.revokeSessions(ids), false); };

  return (
    <>
      <PageHeader title="Security Center" description="Sessions, sign-in activity and active protections." />
      <dl className="panel animate-fade-in mb-4 grid grid-cols-2 lg:grid-cols-4">
        {[
          [isMock ? String(s.sessions.length) : "1 (current)", "active sessions"],
          [`${s.idleMinutes} min`, "idle timeout"],
          [s.revealed ? "Visible" : "Masked", "patient details"],
          ["Enforced", "API RBAC & JWT"],
        ].map(([v, l]) => (
          <div key={l} className="p-4"><dd className="text-xl font-semibold">{v}</dd><dt className="text-xs text-mute">{l}</dt></div>
        ))}
      </dl>
      {isMock && (
        <section className="panel mb-4"><div className="flex items-center justify-between border-b border-line p-3.5"><h2 className="font-semibold">Active sessions</h2>{others.length > 0 && <button className="btn btn-danger" onClick={() => setAsk(others)}>Sign out all others</button>}</div>
          <div className="overflow-x-auto"><table className="w-full text-[13px]"><thead><tr>{["Device", "Network", "Started", "Status", ""].map((h) => <th key={h} className="th">{h}</th>)}</tr></thead><tbody>{s.sessions.map((x) => <tr key={x.id}><td className="td">{x.device}</td><td className="td">{x.network}</td><td className="td">{x.started}</td><td className="td">{x.current ? "This session" : "Active"}</td><td className="td">{!x.current && <button className="btn btn-danger" onClick={() => setAsk([x.id])}>Revoke</button>}</td></tr>)}</tbody></table></div>
        </section>
      )}
      <section className="panel animate-fade-in mb-4">
        <div className="border-b border-line p-3.5"><h2 className="font-semibold">Recent security events</h2></div>
        {loadingEvents ? <Skeleton rows={4} /> : eventsError ? <p className="p-4 text-sm text-err">{eventsError}</p> : ev.length === 0 ? <p className="p-4 text-mute">No security events recorded yet.</p> : (
          <div className="overflow-x-auto"><table className="w-full text-[13px]"><thead><tr>{["Time", "User", "Event", "Detail", "Result"].map((h) => <th key={h} className="th">{h}</th>)}</tr></thead><tbody>{ev.map((a) => <tr key={a.id}><td className="td whitespace-nowrap">{a.timestamp}</td><td className="td">{a.user}</td><td className="td">{a.action}</td><td className="td">{a.resource}</td><td className="td">{a.result}</td></tr>)}</tbody></table></div>
        )}
      </section>
      <div className="grid gap-4 lg:grid-cols-2">
        <section className="panel"><div className="border-b border-line p-3.5"><h2 className="font-semibold">Active in this app</h2></div><ul className="divide-y divide-line">{ACTIVE.map((t) => <li key={t} className="flex items-center justify-between gap-3 px-4 py-3">{t}<Status tone="ok">Active</Status></li>)}</ul></section>
        <section className="panel"><div className="border-b border-line p-3.5"><h2 className="font-semibold">Backend security controls</h2></div><ul className="divide-y divide-line">{BACKEND.map((t) => <li key={t} className="px-4 py-3">{t}</li>)}</ul></section>
      </div>
      <Modal open={!!ask} title={ask && ask.length > 1 ? "Sign out all other sessions?" : "Revoke this session?"} onClose={() => setAsk(null)} footer={<><button className="btn" onClick={() => setAsk(null)}>Cancel</button><button className="btn btn-primary" onClick={go}>Confirm</button></>}><p className="text-mute">{ask && ask.length > 1 ? `${ask.length} other sessions` : "This session"} will be signed out immediately.</p></Modal>
    </>
  );
}
