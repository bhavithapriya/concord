"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Modal } from "@/components/ui/Modal";
import { LogoMark } from "@/components/layout/Sidebar";
import { useStore } from "@/lib/store";
export const REASONS = ["Treatment or care coordination", "Identity verification", "Data quality check", "Audit or investigation", "Other"];

export function RevealDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const { reveal } = useStore(); const [r, setR] = useState(REASONS[0]), [n, setN] = useState("");
  return (
    <Modal open={open} title="Reveal patient details?" onClose={onClose} footer={<><button className="btn" onClick={onClose}>Cancel</button><button className="btn btn-primary" onClick={() => { reveal(r + (n.trim() ? `. ${n.trim()}` : "")); onClose(); }}>Reveal for 5 minutes</button></>}>
      <p className="text-mute">Names, dates of birth, phone numbers and addresses become visible on every screen for 5 minutes. Your reason is logged.</p>
      <label className="block text-mute">Reason (required)<select className="field" value={r} onChange={(e) => setR(e.target.value)}>{REASONS.map((x) => <option key={x}>{x}</option>)}</select></label>
      <label className="block text-mute">Note (optional)<textarea className="field" rows={2} value={n} onChange={(e) => setN(e.target.value)} /></label>
    </Modal>
  );
}
/** Password + 6-digit code check. MOCK: any password and any 6 digits pass. The real check happens on the server. */
export function StepUpDialog() {
  const { stepReq, resolveStep, cancelStep } = useStore(); const [pw, setPw] = useState(""), [code, setCode] = useState(""), [err, setErr] = useState("");
  useEffect(() => { if (stepReq) { setPw(""); setCode(""); setErr(""); } }, [stepReq]);
  const submit = () => { if (pw && /^\d{6}$/.test(code)) { resolveStep(true); return; } const left = resolveStep(false); if (left > 0) setErr(`Enter your password and a 6-digit code. ${left} attempts left.`); };
  return (
    <Modal open={!!stepReq} title="Confirm it's you" onClose={cancelStep} footer={<><button className="btn" onClick={cancelStep}>Cancel</button><button className="btn btn-primary" onClick={submit}>Confirm</button></>}>
      <p className="text-mute">To {stepReq?.label}, enter your password and a 6-digit verification code. (Demo: any password and any 6 digits.)</p>
      {err && <div role="alert" className="rounded bg-errbg p-2 text-err">{err}</div>}
      <label className="block text-mute">Password<input className="field" type="password" autoComplete="current-password" value={pw} onChange={(e) => setPw(e.target.value)} /></label>
      <label className="block text-mute">Verification code<input className="field" inputMode="numeric" maxLength={6} autoComplete="one-time-code" value={code} onChange={(e) => setCode(e.target.value)} /></label>
    </Modal>
  );
}
export function LockScreen() {
  const { locked, unlock, signOut } = useStore(); const router = useRouter(); const [pw, setPw] = useState(""), [err, setErr] = useState("");
  if (!locked) return null;
  return (
    <div role="dialog" aria-modal="true" aria-labelledby="lk" className="fixed inset-0 z-50 grid place-items-center bg-canvas p-4">
      <form className="panel w-full max-w-sm p-7" onSubmit={(e) => { e.preventDefault(); const m = unlock(pw); if (m) setErr(m); else setPw(""); }}>
        <div className="mb-3 flex items-center gap-2 text-accent"><LogoMark size={28} /><span className="text-xl font-semibold tracking-[.07em] text-ink">CONCORD</span></div>
        <h1 id="lk" className="text-lg font-semibold">Session locked</h1><p className="mb-3 text-mute">CONCORD locked this session to protect patient data.</p>
        {err && <div role="alert" className="mb-2 rounded bg-errbg p-2 text-err">{err}</div>}
        <label className="block text-mute">Password<input autoFocus className="field" type="password" autoComplete="current-password" value={pw} onChange={(e) => setPw(e.target.value)} /></label>
        <button className="btn btn-primary mt-4 w-full py-2">Unlock</button>
        <button type="button" className="btn mt-2 w-full" onClick={() => { signOut(); router.replace("/login"); }}>Sign out</button>
      </form>
    </div>
  );
}
export function IdleBanner() {
  const { idleLeft, touch } = useStore();
  if (idleLeft === null) return null;
  return <div role="alert" className="fixed left-1/2 top-3 z-50 flex -translate-x-1/2 items-center gap-3 rounded-lg border border-warn bg-warnbg px-4 py-2.5 text-warn shadow-lg">You will be locked in <b aria-live="off">{idleLeft}</b> s because of inactivity.<button className="btn text-ink" onClick={touch}>Stay signed in</button></div>;
}
export function Watermark() {
  const { user, locked } = useStore(); const [t, setT] = useState("");
  useEffect(() => { setT(new Date().toISOString().slice(0, 16).replace("T", " ")); }, [user, locked]);
  if (!user || locked || !t) return null;
  const txt = `${user.name} · ${t} · CONCORD demo`.replace(/[<>&"]/g, "");
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="340" height="180"><text x="20" y="100" transform="rotate(-20 170 90)" fill="#808080" fill-opacity="0.13" font-family="sans-serif" font-size="14">${txt}</text></svg>`;
  return <div aria-hidden className="pointer-events-none fixed inset-0 z-[6]" style={{ backgroundImage: `url("data:image/svg+xml,${encodeURIComponent(svg)}")` }} />;
}
