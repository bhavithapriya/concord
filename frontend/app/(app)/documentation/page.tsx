import { PageHeader } from "@/components/layout/PageHeader";
const TOC = [["workflow", "How CONCORD works"], ["roles", "Roles"], ["screens", "Screens"], ["security", "Security model"], ["api", "API contract"], ["keys", "Keyboard and accessibility"], ["limits", "Known limits"]] as const;
const ENDPOINTS: [string, string, string, string][] = [
  ["GET", "/cases", "ResolutionCase[]", "Cases with fields, confidence, status, AI run and log. The server must apply masking."],
  ["POST", "/cases/{id}/decision", "{ status, note }", "Confirm, reject, pend, escalate or unlink. Requires a recent step-up for unlink. The server writes the audit event."],
  ["POST", "/cases/{id}/corrections", "{ field, side, value, note }", "Corrects one source value and marks the analysis stale."],
  ["GET", "/patients", "Patient[]", "Unified patient list. Names and dates of birth masked unless a reveal grant is active."],
  ["GET", "/sessions", "SessionInfo[]", "Active sessions for the signed-in user."],
  ["DELETE", "/sessions/{id}", "-", "Revokes one session."],
  ["GET", "/system/status", "SystemStatus[]", "Health of API, identity resolution, FHIR services, database and exchange."],
  ["PUT", "/settings/thresholds", "{ match, reject, term, note }", "Administrator only. Applies to new analyses only."],
];
const NEXT: [string, string][] = [
  ["POST /auth/login, /auth/logout, /auth/step-up", "Identity provider flow with MFA, HTTP-only cookie session, and a short-lived step-up grant."],
  ["POST /reveal", "Starts a time-limited reveal grant with a reason. The API returns unmasked values only while it is active."],
  ["GET /audit", "Tamper-evident audit log, written by the server for every access and change."],
  ["POST /datasets (multipart)", "Server-side upload with file checks, malware scan and isolated parsing. Returns a profile and suggested mapping."],
  ["GET/POST /mappings", "Terminology suggestions from the agent layer, plus approve, correct and reject."],
  ["GET/POST /exchanges", "FHIR exchange queue, retry and validation results from HAPI FHIR."],
];
const h2 = "scroll-mt-20 text-lg font-semibold";
export default function DocumentationPage() {
  return (
    <>
      <PageHeader title="Documentation" description="How CONCORD works, what each screen does, and what your backend needs to provide." />
      <div className="grid gap-6 lg:grid-cols-[220px_1fr]">
        <nav aria-label="On this page" className="panel h-fit p-3 lg:sticky lg:top-20"><ul className="space-y-1">{TOC.map(([id, l]) => <li key={id}><a className="block rounded px-2 py-1 text-lnk hover:bg-canvas" href={`#${id}`}>{l}</a></li>)}</ul></nav>
        <article className="max-w-3xl space-y-8 [&_p]:text-mute [&_li]:text-mute">
          <section><h2 id="workflow" className={h2}>How CONCORD works</h2>
            <p className="mt-2">Hospital data comes in, is cleaned and mapped to one common schema, and CONCORD proposes which records are the same patient. People decide the uncertain ones. Approved data becomes FHIR R4, is validated, and is exchanged through the API.</p>
            <ol className="mt-3 list-decimal space-y-1 pl-5"><li><b className="text-ink">Ingest:</b> upload CSV, Excel (.xlsx) or JSON. Profile it, map columns, validate and process.</li><li><b className="text-ink">Map terminology:</b> local codes become standard codes (ICD-10, LOINC, RxNorm, SNOMED CT). A person approves each mapping.</li><li><b className="text-ink">Resolve identity:</b> the AI suggests MATCH, NO_MATCH or REVIEW using thresholds an administrator sets.</li><li><b className="text-ink">Review:</b> reviewers confirm, reject, correct, escalate or unlink, with notes. Every decision is logged.</li><li><b className="text-ink">Transform and validate:</b> common schema to FHIR R4, then structural checks.</li><li><b className="text-ink">Exchange:</b> validated resources go to the destination hospital through the API.</li></ol></section>
          <section><h2 id="roles" className={h2}>Roles</h2>
            <ul className="mt-2 list-disc space-y-1 pl-5"><li><b className="text-ink">Administrator:</b> hospitals, access, thresholds, idle timeout.</li><li><b className="text-ink">Clinical Reviewer:</b> decides uncertain matches and approves mappings.</li><li><b className="text-ink">Interoperability Operator:</b> runs ingestion, transformation and exchange.</li><li><b className="text-ink">Auditor:</b> reads the audit trail.</li></ul><p className="mt-2">Mock mode uses a role label selected at sign-in. Live mode derives the displayed role from the authenticated backend user; the backend enforces permissions.</p></section>
          <section><h2 id="screens" className={h2}>Screens</h2>
            <ul className="mt-2 list-disc space-y-1 pl-5"><li><b className="text-ink">Overview:</b> what needs attention, counts, data flow and system status.</li><li><b className="text-ink">Data Ingestion:</b> add, profile, map, validate, process and download datasets. Remove a dataset from the list at any time.</li><li><b className="text-ink">Terminology Mapping:</b> review suggested code mappings, alternatives and evidence.</li><li><b className="text-ink">Patients, Identity Resolution, Review Queue:</b> records, the decision screen, and cases waiting for a person.</li><li><b className="text-ink">Transformation, Validation, API Exchange:</b> the FHIR path, issues to fix, and exchange status with retry.</li><li><b className="text-ink">Hospitals, Analytics, Audit, Security Center, Settings:</b> network health, quality trends, the log, sessions, and configuration.</li></ul></section>
          <section><h2 id="security" className={h2}>Security model</h2>
            <p className="mt-2">Patient details are masked until someone reveals them with a reason. Reveals last 5 minutes and are logged. Risky actions ask for a password and 6-digit code. Idle sessions warn, then lock. A watermark shows the user and time.</p>
            <p className="mt-2"><b className="text-ink">The browser is not the security boundary.</b> These features are for people. The backend must enforce:</p>
            <ul className="mt-2 list-disc space-y-1 pl-5"><li>Authenticate sign-in through FastAPI and validate access tokens.</li><li>A permission check on every request, and masking decided by the API.</li><li>Per-hospital data isolation, encryption in transit and at rest.</li><li>Tamper-evident audit logs written by the server.</li><li>HAPI FHIR kept private behind FastAPI. The browser never calls the model or FHIR server.</li><li>Uploads checked and parsed on the server. No patient data sent to outside model providers.</li></ul></section>
          <section><h2 id="api" className={h2}>API contract</h2>
            <p className="mt-2">The client lives in <code className="rounded bg-canvas px-1">lib/api.ts</code> and sends the saved access token as a bearer token in the <code className="rounded bg-canvas px-1">Authorization</code> header, along with cookies. A 401 clears the token and signs the user out; a 403 indicates that the role is not allowed.</p>
            <div className="panel mt-3 overflow-x-auto"><table className="w-full text-[13px]"><thead><tr>{["Method", "Path", "Body or result", "Notes"].map((h) => <th key={h} scope="col" className="th">{h}</th>)}</tr></thead><tbody>{ENDPOINTS.map((e) => <tr key={e[1] + e[0]}><td className="td font-mono text-xs">{e[0]}</td><td className="td font-mono text-xs">{e[1]}</td><td className="td font-mono text-xs">{e[2]}</td><td className="td text-mute">{e[3]}</td></tr>)}</tbody></table></div>
            <h3 className="mt-4 font-semibold">Endpoints the next version needs</h3>
            <ul className="mt-2 list-disc space-y-1 pl-5">{NEXT.map(([a, b]) => <li key={a}><code className="rounded bg-canvas px-1">{a}</code>: {b}</li>)}</ul>
            <h3 className="mt-4 font-semibold">Example case</h3>
            <pre tabIndex={0} className="mt-2 overflow-auto rounded-lg bg-canvas p-3.5 font-mono text-xs leading-relaxed">{`{
  "id": "RC-2041", "patientAId": "A-10294", "patientBId": "B-88421",
  "confidence": 96.8, "status": "Open", "priority": "High",
  "fields": [{ "label": "Phone", "a": "+91 …", "b": "+91 …", "state": "conflict" }],
  "run": { "id": "RUN-2041A7", "model": "…", "orchestrator": "LangGraph",
           "steps": [{ "name": "Patient resolution", "status": "Completed", "summary": "…" }] }
}`}</pre></section>
          <section><h2 id="keys" className={h2}>Keyboard and accessibility</h2>
            <ul className="mt-2 list-disc space-y-1 pl-5"><li><kbd className="rounded border border-line px-1">Ctrl</kbd> + <kbd className="rounded border border-line px-1">K</kbd> focuses search.</li><li>Tabs (for example on Transformation) use the left and right arrow keys.</li><li>Dialogs trap focus, close with Esc, and return focus to where you were.</li><li>Status always shows an icon and text, never colour alone. Motion stops when your system asks for reduced motion.</li><li>Each chart has a table version under &quot;View as table&quot;.</li></ul></section>
          <section><h2 id="limits" className={h2}>Known limits</h2>
            <ul className="mt-2 list-disc space-y-1 pl-5"><li>Mock mode uses synthetic data held in the browser tab. It resets when you reload or sign out.</li><li>Excel support covers .xlsx only. Legacy .xls files must be saved as .xlsx, CSV or JSON.</li><li>AI confidence, model names and prompt versions are demo values. Re-run scoring is a simple formula.</li><li>Undo reverses what you see. With a real backend it needs a server-side revert.</li><li>Terminology codes are examples. Verify them against the official releases before any real use.</li><li>This is not a compliance certification. Compliance depends on your backend, contracts and process.</li></ul></section>
        </article>
      </div>
    </>
  );
}
