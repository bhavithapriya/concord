import Link from "next/link";
import { ArrowRight, Building2, FileCode2, Lock, ShieldCheck, UserCheck, Users } from "lucide-react";

function HospitalNode({
  name,
  subtitle,
  className,
}: {
  name: string;
  subtitle: string;
  className?: string;
}) {
  return (
    <div
      className={`flex flex-col items-center rounded-xl border border-[#DCE6EA] bg-white/95 px-4 py-3 shadow-sm backdrop-blur-sm ${className ?? ""}`}
    >
      <div className="mb-1.5 grid h-11 w-11 place-items-center rounded-lg bg-[#E6F4F7] text-[#087EA4]">
        <Building2 className="h-6 w-6" />
      </div>
      <div className="text-sm font-semibold text-[#12303A]">{name}</div>
      <div className="text-[11px] text-[#5B7078]">{subtitle}</div>
    </div>
  );
}

export default function LandingPage() {
  return (
    <div className="min-h-screen bg-gradient-to-br from-[#EDF6F9] via-[#F9FCFD] to-[#E3F2F6] text-[#12303A] flex flex-col justify-between">
      <main className="mx-auto flex w-full max-w-7xl flex-1 flex-col justify-center px-6 py-12 lg:px-10 lg:py-16">
        <div className="grid items-center gap-12 lg:grid-cols-12">
          {/* Left Hero */}
          <div className="lg:col-span-5">
            <div className="flex items-center gap-3">
              <div className="grid h-14 w-14 place-items-center rounded-2xl bg-gradient-to-br from-[#0FAF9A] to-[#087EA4] text-white shadow-md">
                <svg viewBox="0 0 40 40" width={34} height={34} aria-hidden>
                  <path
                    d="M31 10a15 15 0 1 0 0 20"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="5.5"
                    strokeLinecap="round"
                  />
                </svg>
              </div>
              <div>
                <div className="text-3xl font-bold tracking-[0.08em] text-[#123B4A]">CONCORD</div>
                <div className="text-xs font-medium text-[#087EA4]">
                  Healthcare Interoperability &amp; Patient Identity Platform
                </div>
              </div>
            </div>

            <h1 className="mt-8 text-3xl font-bold leading-tight tracking-tight text-[#12303A] sm:text-4xl">
              Connect Hospitals. Match Patients. Share Securely.
            </h1>

            <p className="mt-4 text-base leading-relaxed text-[#5B7078]">
              A privacy-preserving platform for unified patient identity and seamless health data
              exchange across healthcare systems.
            </p>

            <div className="mt-8 flex flex-wrap items-center gap-4">
              <Link
                href="/login"
                className="inline-flex items-center gap-2 rounded-lg bg-[#123B4A] px-6 py-3 text-sm font-semibold text-white shadow-md transition-all hover:bg-[#174E5C] active:scale-[0.98]"
              >
                Get Started
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                href="/overview"
                className="inline-flex items-center gap-2 rounded-lg border border-[#DCE6EA] bg-white px-5 py-3 text-sm font-medium text-[#12303A] transition-colors hover:bg-[#F5F9FA]"
              >
                Open Workspace
              </Link>
            </div>
          </div>

          {/* Right Network Visual */}
          <div className="lg:col-span-7">
            <div className="relative mx-auto flex max-w-2xl flex-col items-center justify-center rounded-2xl border border-[#DCE6EA]/80 bg-white/60 p-6 shadow-sm backdrop-blur-md sm:p-10">
              {/* Top Row: Hospital A & Hospital B */}
              <div className="grid w-full grid-cols-2 items-center gap-6 sm:gap-12">
                <div className="flex flex-col items-center">
                  <HospitalNode name="Hospital A" subtitle="Connected Node" />
                  <div className="mt-2 inline-flex items-center gap-1 rounded-full bg-[#E3F1F7] px-2.5 py-0.5 text-[11px] font-medium text-[#0A6285]">
                    <FileCode2 className="h-3 w-3" /> FHIR R4
                  </div>
                </div>
                <div className="flex flex-col items-center">
                  <HospitalNode name="Hospital B" subtitle="Connected Node" />
                  <div className="mt-2 inline-flex items-center gap-1 rounded-full bg-[#E3F1F7] px-2.5 py-0.5 text-[11px] font-medium text-[#0A6285]">
                    <Lock className="h-3 w-3" /> Encrypted
                  </div>
                </div>
              </div>

              {/* Center Hub */}
              <div className="my-6 flex flex-col items-center">
                <div className="relative grid h-28 w-28 place-items-center rounded-full bg-gradient-to-br from-[#123B4A] to-[#087EA4] text-white shadow-xl ring-8 ring-[#0FAF9A]/15">
                  <svg viewBox="0 0 40 40" width={40} height={40} aria-hidden>
                    <path
                      d="M31 10a15 15 0 1 0 0 20"
                      fill="none"
                      stroke="#2DD4BF"
                      strokeWidth="5"
                      strokeLinecap="round"
                    />
                  </svg>
                  <span className="mt-1 text-[11px] font-bold tracking-widest text-white">
                    CONCORD
                  </span>
                </div>
              </div>

              {/* Bottom Row: Hospital C */}
              <div className="flex flex-col items-center">
                <div className="mb-2 inline-flex items-center gap-1 rounded-full bg-[#E6F4EC] px-2.5 py-0.5 text-[11px] font-medium text-[#1B7F4B]">
                  <ShieldCheck className="h-3 w-3" /> Verified Exchange
                </div>
                <HospitalNode name="Hospital C" subtitle="Connected Node" />
              </div>
            </div>
          </div>
        </div>

        {/* Bottom 4 Feature Cards */}
        <div className="mt-12 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <div className="flex items-center gap-3 rounded-xl border border-[#DCE6EA] bg-white/90 p-4 shadow-sm">
            <div className="grid h-10 w-10 shrink-0 place-items-center rounded-lg bg-[#E3F1F7] text-[#087EA4]">
              <Users className="h-5 w-5" />
            </div>
            <div className="text-sm font-semibold text-[#12303A]">Patient Identity Resolution</div>
          </div>

          <div className="flex items-center gap-3 rounded-xl border border-[#DCE6EA] bg-white/90 p-4 shadow-sm">
            <div className="grid h-10 w-10 shrink-0 place-items-center rounded-lg bg-[#E3F1F7] text-[#087EA4]">
              <FileCode2 className="h-5 w-5" />
            </div>
            <div className="text-sm font-semibold text-[#12303A]">FHIR-based Data Exchange</div>
          </div>

          <div className="flex items-center gap-3 rounded-xl border border-[#DCE6EA] bg-white/90 p-4 shadow-sm">
            <div className="grid h-10 w-10 shrink-0 place-items-center rounded-lg bg-[#FDF1D8] text-[#8A5A00]">
              <UserCheck className="h-5 w-5" />
            </div>
            <div className="text-sm font-semibold text-[#12303A]">Human-in-the-Loop Review</div>
          </div>

          <div className="flex items-center gap-3 rounded-xl border border-[#DCE6EA] bg-white/90 p-4 shadow-sm">
            <div className="grid h-10 w-10 shrink-0 place-items-center rounded-lg bg-[#E6F4EC] text-[#1B7F4B]">
              <ShieldCheck className="h-5 w-5" />
            </div>
            <div className="text-sm font-semibold text-[#12303A]">Secure &amp; Privacy-Preserving</div>
          </div>
        </div>
      </main>
    </div>
  );
}
