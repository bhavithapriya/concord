"use client";
import { useState } from "react";
import { PageHeader } from "@/components/layout/PageHeader";
import { Modal } from "@/components/ui/Modal";
import { Status } from "@/components/ui/Status";
import { useStore } from "@/lib/store";
const EVENTS = ["Signed in", "Signed out", "Re-authenticated", "Session locked", "Session unlocked", "Patient data revealed", "Patient data hidden", "Session revoked", "Account locked", "Thresholds changed", "Idle timeout changed"];
const ACTIVE = ["Patient details masked by default", "Reveal needs a reason, lasts 5 minutes, and is logged", "Password and code check before unlinking and threshold changes", "Idle warning, then lock", "Every sign-in, reveal and decision is logged", "Values are rendered as text, never HTML", "Watermark with user and time", "Security headers and a content security policy (next.config.mjs)"];
const BACKEND = ["Single sign-on with multi-factor, sessions in secure HTTP-only cookies", "Role checks on every request, not just hidden buttons", "Masking and reveal enforced in the API, not the browser", "Per-hospital data isolation and encryption in transit and at rest", "CSRF protection and tamper-evident audit logs", "Private HAPI FHIR behind FastAPI only", "Uploads checked and parsed on the server; no patient data to outside model providers"];
export default function SecurityPage() {
  const s = useStore(); const [ask, setAsk] = useState<string[] | null>(null);
  const others = s.sessions.filter((x) => !x.current).map((x) => x.id);
  const ev = s.audit.filter((a) => EVENTS.includes(a.action)).slice(0, 12);
  const go = () => { const ids = ask ?? []; setAsk(null); s.stepUp("revoke a session", () => s.revokeSessions(ids), false); };
  return (
    <>
      <PageHeader title="Security Center" description="Sessions, sign-in activity and the protections active in this preview." />
      <dl className="panel mb-4 grid grid-cols-2 lg:grid-cols-4">{[[String(s.sessions.length), "active sessions"], [`${s.idleMinutes} min`, "idle timeout"], [s.revealed ? "Visible" : "Masked", "patient details"], ["Required", "multi-factor (demo)"]].map(([v, l]) => <div key={l} className="p-4"><dd className="text-xl font-semibold">{v}</dd><dt className="text-xs text-mute">{l}</dt></div>)}</dl>
      <section className="panel mb-4"><div className="flex items-center justify-between border-b border-line p-3.5"><h2 className="font-semibold">Active sessions</h2>{others.length > 0 && <button className="btn btn-danger" onClick={() => setAsk(others)}>Sign out all others</button>}</div>
        <div className="overflow-x-auto"><table className="w-full text-[13px]"><thead><tr>{["Device", "Network", "Started", "Status", ""].map((h) => <th key={h} className="th">{h}</th>)}</tr></thead><tbody>{s.sessions.map((x) => <tr key={x.id}><td className="td">{x.device}</td><td className="td">{x.network}</td><td className="td">{x.started}</td><td className="td">{x.current ? "This session" : "Active"}</td><td className="td">{!x.current && <button className="btn btn-danger" onClick={() => setAsk([x.id])}>Revoke</button>}</td></tr>)}</tbody></table></div></section>
      <section className="panel mb-4"><div className="border-b border-line p-3.5"><h2 className="font-semibold">Recent security events</h2></div>{ev.length === 0 ? <p className="p-4 text-mute">No security events yet.</p> : <div className="overflow-x-auto"><table className="w-full text-[13px]"><thead><tr>{["Time", "User", "Event", "Detail", "Result"].map((h) => <th key={h} className="th">{h}</th>)}</tr></thead><tbody>{ev.map((a) => <tr key={a.id}><td className="td">{a.timestamp}</td><td className="td">{a.user}</td><td className="td">{a.action}</td><td className="td">{a.resource}</td><td className="td">{a.result}</td></tr>)}</tbody></table></div>}</section>
      <div className="grid gap-4 lg:grid-cols-2">
        <section className="panel"><div className="border-b border-line p-3.5"><h2 className="font-semibold">Active in this app</h2></div><ul className="divide-y divide-line">{ACTIVE.map((t) => <li key={t} className="flex items-center justify-between gap-3 px-4 py-3">{t}<Status tone="ok">Active</Status></li>)}</ul></section>
        <section className="panel"><div className="border-b border-line p-3.5"><h2 className="font-semibold">Your backend must enforce</h2></div><ul className="divide-y divide-line">{BACKEND.map((t) => <li key={t} className="px-4 py-3">{t}</li>)}</ul><p className="border-t border-line p-3.5 text-xs text-mute">This page is a design aid. It is not a compliance certification.</p></section>
      </div>
      <Modal open={!!ask} title={ask && ask.length > 1 ? "Sign out all other sessions?" : "Revoke this session?"} onClose={() => setAsk(null)} footer={<><button className="btn" onClick={() => setAsk(null)}>Cancel</button><button className="btn btn-primary" onClick={go}>Confirm</button></>}><p className="text-mute">{ask && ask.length > 1 ? `${ask.length} other sessions` : "This session"} will be signed out immediately.</p></Modal>
    </>
  );
}
