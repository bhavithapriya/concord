"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import clsx from "clsx";
import { BookOpen, ExternalLink, Search, ShieldAlert } from "lucide-react";

import { PageHeader } from "@/components/layout/PageHeader";
import { EmptyState } from "@/components/ui/EmptyState";
import { StatusBadge } from "@/components/ui/StatusBadge";

interface DocSection {
  id: string;
  title: string;
  summary: string;
  content: React.ReactNode;
}

const API_ENDPOINTS = [
  { method: "POST", path: "/api/v1/auth/login", auth: "Public", desc: "Authenticate with email + password and issue JWT" },
  { method: "GET", path: "/api/v1/auth/me", auth: "Authenticated", desc: "Return current user profile and effective role" },
  { method: "POST", path: "/api/v1/ingestion/", auth: "Admin, Operator", desc: "Ingest Hospital A CSV or Hospital B JSON into PostgreSQL" },
  { method: "GET", path: "/api/v1/patients/", auth: "All 4 roles", desc: "List unified Concord patient records" },
  { method: "GET", path: "/api/v1/patients/{id}", auth: "All 4 roles", desc: "Retrieve masked/unmasked patient details" },
  { method: "POST", path: "/api/v1/matching/run", auth: "Admin, Reviewer", desc: "Run LangGraph cross-hospital identity matching" },
  { method: "GET", path: "/api/v1/reviews/pending", auth: "Admin, Reviewer", desc: "List pending human-review cases" },
  { method: "POST", path: "/api/v1/reviews/{id}/decision", auth: "Admin, Reviewer", desc: "Submit MATCH or NO_MATCH human decision" },
  { method: "POST", path: "/api/v1/fhir/convert-patient/{id}", auth: "Admin, Operator", desc: "Convert, validate clinical resources, and submit to HAPI FHIR" },
  { method: "GET", path: "/api/v1/hospitals/", auth: "All 4 roles", desc: "List registered hospitals, status, and ingested counts" },
  { method: "GET", path: "/api/v1/audit/", auth: "Admin, Auditor", desc: "Query tamper-evident hash-chained audit events" },
  { method: "GET", path: "/api/v1/audit/verify", auth: "Admin, Auditor", desc: "Verify SHA-256 hash-chain integrity" },
] as const;

export default function DocumentationPage() {
  const [query, setQuery] = useState("");
  const [activeId, setActiveId] = useState("overview");

  const apiBase =
    process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/+$/, "") || "http://127.0.0.1:8000";

  const sections: DocSection[] = useMemo(
    () => [
      {
        id: "overview",
        title: "1. Documentation Overview",
        summary: "Introduction to CONCORD Healthcare Interoperability & Patient Identity Platform.",
        content: (
          <div className="space-y-3 text-sm text-ink">
            <p>
              <strong>CONCORD</strong> is a healthcare interoperability and patient identity resolution platform built with Next.js, FastAPI, PostgreSQL, LangGraph, and HL7 FHIR R4 (HAPI FHIR).
            </p>
            <p className="text-mute">
              Use the sidebar to jump between architecture, ingestion, identity matching, human review, FHIR R4 exchange, RBAC, audit logging, and known limitations.
            </p>
          </div>
        ),
      },
      {
        id: "getting-started",
        title: "2. Getting Started",
        summary: "Sign in, verify backend connectivity, and navigate by role.",
        content: (
          <ol className="list-decimal space-y-2 pl-5 text-sm text-ink">
            <li>Sign in at <Link href="/login" className="font-medium text-lnk hover:underline">/login</Link> using your PostgreSQL-backed account.</li>
            <li>Review live system health and KPIs on <Link href="/overview" className="font-medium text-lnk hover:underline">/overview</Link>.</li>
            <li>Ingest hospital datasets on <Link href="/ingestion" className="font-medium text-lnk hover:underline">/ingestion</Link>, then run matching on <Link href="/resolution" className="font-medium text-lnk hover:underline">/resolution</Link>.</li>
          </ol>
        ),
      },
      {
        id: "architecture",
        title: "3. System Architecture",
        summary: "Next.js frontend, FastAPI backend, PostgreSQL, LangGraph, and HAPI FHIR R4.",
        content: (
          <div className="space-y-2 text-sm text-ink">
            <p><strong>Frontend:</strong> Next.js 14 (App Router, TypeScript, Tailwind CSS) communicating with FastAPI over REST + JWT.</p>
            <p><strong>Backend:</strong> FastAPI with SQLAlchemy + Alembic migrations targeting PostgreSQL.</p>
            <p><strong>Identity &amp; Standards:</strong> LangGraph-orchestrated patient matching and HL7 FHIR R4 resource conversion/submission to HAPI FHIR.</p>
          </div>
        ),
      },
      {
        id: "ingestion",
        title: "4. Data Ingestion",
        summary: "Hospital A encounter-level CSV and Hospital B JSON ingestion.",
        content: (
          <div className="space-y-2 text-sm text-ink">
            <p><strong>Hospital A (CSV):</strong> Encounter-level rows are grouped by <code className="rounded bg-canvas px-1">Patient_ID</code> and validated for <code className="rounded bg-canvas px-1">(Patient_ID, Encounter_ID)</code> uniqueness while preserving all clinical records.</p>
            <p><strong>Hospital B (JSON):</strong> Flat patient records are validated for unique <code className="rounded bg-canvas px-1">MRN</code> / Source IDs.</p>
            <p className="text-mute">Duplicate source records are skipped on repeated ingestion without double-counting, and <code className="rounded bg-canvas px-1">HospitalRegistry.last_successful_exchange</code> is updated in the same transaction.</p>
          </div>
        ),
      },
      {
        id: "identity-resolution",
        title: "5. Patient Identity Resolution",
        summary: "LangGraph matching decisions: MATCH, NO_MATCH, and REVIEW.",
        content: (
          <div className="space-y-3 text-sm text-ink">
            <div className="flex flex-wrap gap-2">
              <StatusBadge tone="ok">MATCH</StatusBadge>
              <span>Strong identity evidence. <strong>Does not automatically merge patient records.</strong></span>
            </div>
            <div className="flex flex-wrap gap-2">
              <StatusBadge tone="info">NO_MATCH</StatusBadge>
              <span>Evidence indicates distinct patients. Records remain separate.</span>
            </div>
            <div className="flex flex-wrap gap-2">
              <StatusBadge tone="warn">REVIEW</StatusBadge>
              <span>Conflicting or insufficient evidence. Routed to the Human Review Queue.</span>
            </div>
          </div>
        ),
      },
      {
        id: "human-review",
        title: "6. Human Review Workflow",
        summary: "Clinical Reviewer & Administrator verification on /review.",
        content: (
          <p className="text-sm text-ink">
            Reviewers inspect masked patient A/B demographics, matched/conflicting fields, and LLM reasoning on <Link href="/review" className="font-medium text-lnk hover:underline">/review</Link>, then record an explicit <code className="rounded bg-canvas px-1">MATCH</code> or <code className="rounded bg-canvas px-1">NO_MATCH</code> decision with optional feedback.
          </p>
        ),
      },
      {
        id: "fhir",
        title: "7. FHIR R4 Transformation & Validation",
        summary: "Supported FHIR R4 resources and clinical validation.",
        content: (
          <p className="text-sm text-ink">
            Concord converts PostgreSQL patient and clinical data into <strong>Patient</strong>, <strong>Encounter</strong>, <strong>Condition</strong>, <strong>MedicationRequest</strong>, <strong>Observation</strong>, <strong>Procedure</strong>, and <strong>AllergyIntolerance</strong> resources on <Link href="/fhir/transformation" className="font-medium text-lnk hover:underline">/fhir/transformation</Link>.
          </p>
        ),
      },
      {
        id: "hapi",
        title: "8. HAPI FHIR Integration",
        summary: "Submission to HAPI FHIR R4 and error transparency.",
        content: (
          <p className="text-sm text-ink">
            Validated resources are submitted to the configured HAPI FHIR R4 server. Backend and HAPI errors (such as <code className="rounded bg-canvas px-1">HAPI-0389: SEQ_RESOURCE_ID not found</code>) are surfaced directly without simulated success.
          </p>
        ),
      },
      {
        id: "rbac",
        title: "9. Authentication & RBAC",
        summary: "JWT authentication and four database-authoritative roles.",
        content: (
          <ul className="list-disc space-y-1.5 pl-5 text-sm text-ink">
            <li><strong>Administrator:</strong> Full access to configuration, user management, audit logs, ingestion, and review.</li>
            <li><strong>Clinical Reviewer:</strong> Reviews uncertain AI matches, terminology mappings, and patient records.</li>
            <li><strong>Interoperability Operator:</strong> Manages hospital registry, data ingestion, and FHIR transformation/exchange.</li>
            <li><strong>Auditor:</strong> Read-only oversight of audit logs, analytics, and masked patient records.</li>
          </ul>
        ),
      },
      {
        id: "privacy-audit",
        title: "10. Privacy & Audit",
        summary: "PII masking, logged reveals, and SHA-256 hash-chained audit_events.",
        content: (
          <p className="text-sm text-ink">
            Patient PII is masked by default. Reveals require a reason and are logged. Audit events are persisted in PostgreSQL <code className="rounded bg-canvas px-1">audit_events</code> with SHA-256 hash-chaining, secret redaction, and advisory-lock concurrency protection, verifiable at <Link href="/audit" className="font-medium text-lnk hover:underline">/audit</Link>.
          </p>
        ),
      },
      {
        id: "api-reference",
        title: "11. API Reference",
        summary: "Verified FastAPI v1 endpoints and Swagger UI.",
        content: (
          <div className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-xs text-mute">Interactive OpenAPI documentation:</span>
              <a href={`${apiBase}/docs`} target="_blank" rel="noreferrer" className="btn px-3 py-1 text-xs">
                <span>Open Swagger UI</span>
                <ExternalLink aria-hidden className="h-3.5 w-3.5" />
              </a>
            </div>
            <div className="overflow-x-auto rounded-xl border border-line">
              <table className="w-full text-left text-xs">
                <thead className="bg-canvas/60">
                  <tr>
                    <th className="th">Method</th>
                    <th className="th">Path</th>
                    <th className="th">Authorization</th>
                    <th className="th">Description</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line">
                  {API_ENDPOINTS.map((ep) => (
                    <tr key={ep.path}>
                      <td className="td"><StatusBadge tone={ep.method === "GET" ? "info" : "ok"}>{ep.method}</StatusBadge></td>
                      <td className="td font-mono font-semibold text-ink">{ep.path}</td>
                      <td className="td text-mute">{ep.auth}</td>
                      <td className="td text-ink">{ep.desc}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        ),
      },
      {
        id: "troubleshooting",
        title: "12. Troubleshooting",
        summary: "Common operational checks for PostgreSQL, HAPI FHIR, and Next.js.",
        content: (
          <ul className="list-disc space-y-1.5 pl-5 text-sm text-ink">
            <li><strong>401 Unauthorized:</strong> Ensure your session JWT is active; expired tokens are cleared automatically.</li>
            <li><strong>HAPI FHIR Unavailable:</strong> Check <Link href="/overview" className="font-medium text-lnk hover:underline">/overview</Link> System Health and verify the HAPI FHIR server is running.</li>
            <li><strong>Next.js Chunk 404s:</strong> Never run <code className="rounded bg-canvas px-1">next build</code> and <code className="rounded bg-canvas px-1">next dev</code> concurrently against the same <code className="rounded bg-canvas px-1">.next</code> directory.</li>
          </ul>
        ),
      },
      {
        id: "limitations",
        title: "13. Known Limitations",
        summary: "Transparent engineering limitations and readiness status.",
        content: (
          <div className="space-y-2 rounded-xl border border-warn/30 bg-warnbg/40 p-4 text-sm text-ink">
            <div className="flex items-center gap-2 font-semibold text-warn">
              <ShieldAlert aria-hidden className="h-4 w-4" />
              <span>Concord is not production-ready</span>
            </div>
            <ul className="list-disc space-y-1 pl-5 text-xs text-ink">
              <li>Hospital-level tenant isolation is not implemented.</li>
              <li>Application-level rate limiting remains incomplete.</li>
              <li>Live LLM evaluation is not equivalent to the offline 14-case baseline.</li>
              <li>Interactive browser verification is incomplete for some workflows.</li>
              <li>Database-level audit immutability is not enforced, although hash-chain verification detects tampering.</li>
            </ul>
          </div>
        ),
      },
    ],
    [apiBase]
  );

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return sections;
    return sections.filter(
      (s) => s.title.toLowerCase().includes(q) || s.summary.toLowerCase().includes(q)
    );
  }, [sections, query]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Documentation"
        description="Technical architecture, workflows, RBAC, API reference, and known limitations."
      >
        <a href={`${apiBase}/docs`} target="_blank" rel="noreferrer" className="btn">
          <span>Swagger UI</span>
          <ExternalLink aria-hidden className="h-3.5 w-3.5" />
        </a>
      </PageHeader>

      <div className="grid gap-6 lg:grid-cols-[260px_1fr]">
        <aside className="panel h-fit space-y-3 p-3">
          <div className="flex items-center gap-2 rounded-lg border border-line bg-canvas px-2.5 py-1.5 focus-within:border-action">
            <Search aria-hidden className="h-4 w-4 shrink-0 text-mute" />
            <input
              type="search"
              aria-label="Search documentation"
              placeholder="Search sections..."
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              className="min-w-0 flex-1 bg-transparent text-xs text-ink placeholder:text-mute outline-none"
            />
          </div>
          <nav aria-label="Documentation sections" className="space-y-0.5">
            {filtered.map((s) => (
              <a
                key={s.id}
                href={`#${s.id}`}
                onClick={() => setActiveId(s.id)}
                className={clsx(
                  "flex items-center gap-2 rounded-lg border-l-[3px] px-2.5 py-2 text-xs transition-colors",
                  activeId === s.id
                    ? "border-accent bg-canvas font-semibold text-ink"
                    : "border-transparent text-mute hover:bg-canvas/70 hover:text-ink"
                )}
              >
                <BookOpen aria-hidden className="h-3.5 w-3.5 shrink-0" />
                <span className="truncate">{s.title}</span>
              </a>
            ))}
          </nav>
        </aside>

        <div className="space-y-4">
          {filtered.length === 0 ? (
            <section className="panel">
              <EmptyState
                title="No matching documentation sections"
                action={
                  <button type="button" className="btn" onClick={() => setQuery("")}>
                    Clear search
                  </button>
                }
              />
            </section>
          ) : (
            filtered.map((s) => (
              <section key={s.id} id={s.id} className="panel scroll-mt-20 p-5">
                <h2 className="text-base font-semibold text-ink">{s.title}</h2>
                <p className="mt-0.5 text-xs text-mute">{s.summary}</p>
                <div className="mt-4 border-t border-line pt-4">{s.content}</div>
              </section>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
