"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import {
  Activity,
  ArrowRight,
  Building2,
  Eye,
  EyeOff,
  FileCode2,
  Loader2,
  Lock,
  Mail,
  ShieldCheck,
} from "lucide-react";
import { LogoMark } from "@/components/layout/Sidebar";
import { useStore } from "@/lib/store";

export default function LoginPage() {
  const { user, authReady, signIn } = useStore();
  const router = useRouter();

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [err, setErr] = useState("");
  const [fieldErrors, setFieldErrors] = useState<{ email?: string; password?: string }>({});
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (authReady && user) {
      router.replace("/overview");
    }
  }, [authReady, user, router]);

  const validate = () => {
    const next: { email?: string; password?: string } = {};
    const trimmed = email.trim();
    if (!trimmed) {
      next.email = "Enter your work email address.";
    } else if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmed)) {
      next.email = "Enter a valid email address.";
    }
    if (!password) {
      next.password = "Enter your password.";
    }
    setFieldErrors(next);
    return Object.keys(next).length === 0;
  };

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setErr("");
    if (!validate()) return;

    setSubmitting(true);
    try {
      const message = await signIn(email.trim(), password, "Clinical Reviewer");
      if (message) {
        setErr(message);
      }
    } catch (error) {
      setErr(error instanceof Error ? error.message : "Unable to sign in.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="grid min-h-screen bg-surf lg:grid-cols-2">
      {/* Left 50%: Branding & Interoperability Illustration */}
      <section
        aria-label="Platform overview"
        className="relative flex flex-col justify-between overflow-hidden bg-gradient-to-br from-[#EFF6FF] via-[#F0FDFA] to-[#CCFBF1] px-6 py-8 text-[#0F172A] sm:px-10 lg:px-14 lg:py-12"
      >
        {/* Top Branding */}
        <div className="flex items-center gap-3">
          <div className="grid h-11 w-11 place-items-center rounded-xl bg-[#0B1B3A] text-[#14B8A6] shadow-md">
            <LogoMark size={24} />
          </div>
          <div>
            <div className="text-xl font-bold tracking-[0.08em] text-[#0B1B3A]">CONCORD</div>
            <div className="text-xs font-medium text-[#0F766E]">
              Healthcare Interoperability Platform
            </div>
          </div>
        </div>

        {/* Center Illustration */}
        <div className="my-8 flex flex-col items-center lg:my-0">
          <div className="relative w-full max-w-md rounded-2xl border border-white/80 bg-white/65 p-6 shadow-sm backdrop-blur-md">
            {/* Floating FHIR R4 & Security Badges */}
            <div className="mb-5 flex items-center justify-between gap-2">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-[#BFDBFE] bg-[#EFF6FF] px-3 py-1 text-[11px] font-semibold text-[#1D4ED8] shadow-sm">
                <FileCode2 aria-hidden className="h-3.5 w-3.5" />
                FHIR R4
              </span>
              <span className="inline-flex items-center gap-1.5 rounded-full border border-[#99F6E4] bg-[#F0FDFA] px-3 py-1 text-[11px] font-semibold text-[#0F766E] shadow-sm">
                <Lock aria-hidden className="h-3.5 w-3.5" />
                TLS &amp; JWT
              </span>
            </div>

            {/* Top Two Hospitals */}
            <div className="grid grid-cols-2 gap-4">
              <div className="flex flex-col items-center rounded-xl border border-[#E2E8F0] bg-white p-3 shadow-card">
                <div className="grid h-9 w-9 place-items-center rounded-lg bg-[#EFF6FF] text-[#2563EB]">
                  <Building2 aria-hidden className="h-5 w-5" />
                </div>
                <span className="mt-1.5 text-xs font-semibold text-[#0F172A]">Hospital A</span>
                <span className="text-[10px] text-[#64748B]">Source Node</span>
              </div>

              <div className="flex flex-col items-center rounded-xl border border-[#E2E8F0] bg-white p-3 shadow-card">
                <div className="grid h-9 w-9 place-items-center rounded-lg bg-[#EFF6FF] text-[#2563EB]">
                  <Building2 aria-hidden className="h-5 w-5" />
                </div>
                <span className="mt-1.5 text-xs font-semibold text-[#0F172A]">Hospital B</span>
                <span className="text-[10px] text-[#64748B]">Partner Node</span>
              </div>
            </div>

            {/* Central Glowing Concord Hub */}
            <div className="my-5 flex flex-col items-center">
              <div className="grid h-20 w-20 place-items-center rounded-full bg-gradient-to-br from-[#0B1B3A] to-[#2563EB] text-white shadow-lg ring-8 ring-[#14B8A6]/20">
                <LogoMark size={30} />
              </div>
              <span className="mt-2 text-xs font-bold tracking-widest text-[#0B1B3A]">
                CONCORD HUB
              </span>
            </div>

            {/* Bottom Third Hospital */}
            <div className="flex justify-center">
              <div className="flex w-44 flex-col items-center rounded-xl border border-[#E2E8F0] bg-white p-3 shadow-card">
                <div className="grid h-9 w-9 place-items-center rounded-lg bg-[#F0FDFA] text-[#14B8A6]">
                  <Building2 aria-hidden className="h-5 w-5" />
                </div>
                <span className="mt-1.5 text-xs font-semibold text-[#0F172A]">Hospital C</span>
                <span className="text-[10px] text-[#64748B]">Destination Node</span>
              </div>
            </div>
          </div>

          <h2 className="mt-7 text-center text-xl font-bold tracking-tight text-[#0B1B3A] sm:text-2xl">
            Connect Hospitals. Match Patients. Share Securely.
          </h2>
        </div>

        {/* Bottom 3 Trust Indicators */}
        <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-3">
          <div className="flex items-center justify-center gap-2 rounded-xl border border-white/80 bg-white/75 px-3 py-2.5 text-xs font-semibold text-[#0F172A] shadow-sm">
            <ShieldCheck aria-hidden className="h-4 w-4 shrink-0 text-[#14B8A6]" />
            <span>Privacy-Preserving</span>
          </div>
          <div className="flex items-center justify-center gap-2 rounded-xl border border-white/80 bg-white/75 px-3 py-2.5 text-xs font-semibold text-[#0F172A] shadow-sm">
            <Lock aria-hidden className="h-4 w-4 shrink-0 text-[#2563EB]" />
            <span>Secure Data Exchange</span>
          </div>
          <div className="flex items-center justify-center gap-2 rounded-xl border border-white/80 bg-white/75 px-3 py-2.5 text-xs font-semibold text-[#0F172A] shadow-sm">
            <Activity aria-hidden className="h-4 w-4 shrink-0 text-[#0B1B3A]" />
            <span>Audit Logged</span>
          </div>
        </div>
      </section>

      {/* Right 50%: Clean White Login Card */}
      <main className="flex items-center justify-center bg-surf px-5 py-10 sm:px-8">
        <div className="w-full max-w-[440px] rounded-2xl border border-line bg-surf p-7 shadow-lg sm:p-8">
          <div className="flex items-center gap-2.5">
            <div className="grid h-9 w-9 place-items-center rounded-lg bg-[#0B1B3A] text-[#14B8A6]">
              <LogoMark size={20} />
            </div>
            <span className="text-lg font-bold tracking-[0.07em] text-ink">CONCORD</span>
          </div>

          <h1 className="mt-6 text-2xl font-bold tracking-tight text-ink">Welcome Back</h1>
          <p className="mt-1.5 text-sm text-mute">
            Sign in to access the healthcare interoperability platform.
          </p>

          <div className="mt-4 inline-flex items-center gap-1.5 rounded-full border border-info/20 bg-infobg px-3 py-1 text-xs font-medium text-info">
            <ShieldCheck aria-hidden className="h-3.5 w-3.5 shrink-0" />
            <span>Protected by Role-Based Access Control</span>
          </div>

          {err && (
            <div
              role="alert"
              className="mt-4 rounded-lg border border-err/30 bg-errbg px-3.5 py-2.5 text-sm text-err"
            >
              {err}
            </div>
          )}

          <form className="mt-5 space-y-4" noValidate onSubmit={handleSubmit}>
            <div>
              <label htmlFor="login-email" className="block text-xs font-semibold text-ink">
                Work Email
              </label>
              <div className="relative mt-1.5">
                <Mail
                  aria-hidden
                  className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-mute"
                />
                <input
                  id="login-email"
                  type="email"
                  autoComplete="username"
                  value={email}
                  onChange={(e) => {
                    setEmail(e.target.value);
                    if (fieldErrors.email) setFieldErrors((p) => ({ ...p, email: undefined }));
                  }}
                  aria-invalid={!!fieldErrors.email}
                  aria-describedby={fieldErrors.email ? "login-email-err" : undefined}
                  placeholder="name@hospital.org"
                  className="field mt-0 pl-9"
                />
              </div>
              {fieldErrors.email && (
                <p id="login-email-err" className="mt-1 text-xs text-err">
                  {fieldErrors.email}
                </p>
              )}
            </div>

            <div>
              <label htmlFor="login-password" className="block text-xs font-semibold text-ink">
                Password
              </label>
              <div className="relative mt-1.5">
                <Lock
                  aria-hidden
                  className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-mute"
                />
                <input
                  id="login-password"
                  type={showPassword ? "text" : "password"}
                  autoComplete="current-password"
                  value={password}
                  onChange={(e) => {
                    setPassword(e.target.value);
                    if (fieldErrors.password) setFieldErrors((p) => ({ ...p, password: undefined }));
                  }}
                  aria-invalid={!!fieldErrors.password}
                  aria-describedby={fieldErrors.password ? "login-password-err" : undefined}
                  placeholder="Enter your password"
                  className="field mt-0 pl-9 pr-10"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((s) => !s)}
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded p-1 text-mute transition-colors hover:bg-canvas hover:text-ink"
                >
                  {showPassword ? (
                    <EyeOff aria-hidden className="h-4 w-4" />
                  ) : (
                    <Eye aria-hidden className="h-4 w-4" />
                  )}
                </button>
              </div>
              {fieldErrors.password && (
                <p id="login-password-err" className="mt-1 text-xs text-err">
                  {fieldErrors.password}
                </p>
              )}
            </div>

            <button
              type="submit"
              disabled={!authReady || submitting}
              className="btn btn-primary mt-2 w-full py-2.5 text-sm font-semibold"
            >
              {submitting ? (
                <>
                  <Loader2 aria-hidden className="h-4 w-4 animate-spin" />
                  <span>Signing in…</span>
                </>
              ) : (
                <>
                  <span>Sign In</span>
                  <ArrowRight aria-hidden className="h-4 w-4" />
                </>
              )}
            </button>
          </form>

          <p className="mt-6 border-t border-line pt-4 text-center text-xs text-mute">
            Protected by Role-Based Access Control and Audit Logging.
          </p>
        </div>
      </main>
    </div>
  );
}
