"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { LogoMark } from "@/components/layout/Sidebar";
import { THEMES, useStore } from "@/lib/store";
import { isMock } from "@/lib/api";
import type { Role } from "@/lib/types";
const ROLES: Role[] = ["Administrator", "Clinical Reviewer", "Interoperability Operator", "Auditor"];
export default function LoginPage() {
  const { user, authReady, signIn, theme, setTheme } = useStore(); const router = useRouter();
  const [email, setEmail] = useState(""), [pw, setPw] = useState(""), [role, setRole] = useState<Role>("Clinical Reviewer"), [err, setErr] = useState(""), [submitting, setSubmitting] = useState(false);
  useEffect(() => { if (authReady && user) router.replace("/overview"); }, [authReady, user, router]);
  const submit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault(); setErr(""); setSubmitting(true);
    try { const message = await signIn(email, pw, role); if (message) setErr(message); }
    catch (error) { setErr(error instanceof Error ? error.message : "Unable to sign in."); }
    finally { setSubmitting(false); }
  };
  return (
    <main className="grid min-h-screen place-items-center bg-canvas p-4">
      <form className="panel w-full max-w-md p-8" noValidate onSubmit={submit}>
        <label className="mb-2 block text-right text-xs text-mute">Theme <select className="ml-1 rounded border border-line bg-surf px-2 py-1" value={theme} onChange={(e) => setTheme(e.target.value)}>{THEMES.map((t) => <option key={t.id} value={t.id}>{t.label}</option>)}</select></label>
        <div className="flex items-center justify-center gap-2.5 text-accent"><LogoMark size={40} /><span className="text-4xl font-semibold leading-none tracking-[.07em] text-ink">CONCORD</span></div>
        <p className="mb-5 text-center text-mute">Healthcare Interoperability</p>
        <h1 className="text-lg font-semibold">Sign in</h1>
        {err && <div role="alert" className="mt-2 rounded bg-errbg p-2 text-err">{err}</div>}
        <label className="mt-3 block text-mute">Work email<input className="field" type="email" autoComplete="username" value={email} onChange={(e) => setEmail(e.target.value)} /></label>
        <label className="mt-3 block text-mute">Password<input className="field" type="password" autoComplete="current-password" value={pw} onChange={(e) => setPw(e.target.value)} /></label>
        {isMock && <label className="mt-3 block text-mute">Role (demo only)<select className="field" value={role} onChange={(e) => setRole(e.target.value as Role)}>{ROLES.map((r) => <option key={r}>{r}</option>)}</select></label>}
        <button className="btn btn-primary mt-5 w-full py-2.5" disabled={!authReady || submitting}>{submitting ? "Signing in…" : "Sign in"}</button>
        <p className="mt-3 text-xs text-mute">{isMock ? "Mock mode: any email and password are accepted and the role is only a label. " : ""}In production, sign-in goes through your identity provider with multi-factor, and permissions are enforced by the backend.</p>
      </form>
    </main>
  );
}
