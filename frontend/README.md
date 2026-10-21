# CONCORD frontend (Next.js 14, TypeScript, Tailwind)

```
npm install
cp .env.example .env.local     # leave NEXT_PUBLIC_API_BASE_URL empty for MOCK MODE
npm run dev                    # http://localhost:3000
npm run typecheck && npm run build
```

**Mock mode** (no API URL): synthetic data from `lib/mock.ts`, any email/password signs in, the role is only a label.
**Real mode**: set `NEXT_PUBLIC_API_BASE_URL` to FastAPI. All calls go through `lib/api.ts` (`credentials: "include"`). Endpoint paths are placeholders.

## Architecture
- `lib/types.ts` domain types. `lib/api.ts` typed client + mock adapter. `lib/store.tsx` single source of truth (session, masking/reveal, step-up, idle lock, cases, audit, thresholds). Decisions update Overview, Review Queue, Audit and notifications together.
- `components/security/*` step-up dialog, reveal dialog, idle banner, lock screen, watermark. `next.config.mjs` sets CSP and security headers.

## Screens (all 15 are built)
Login, Overview, Data Ingestion (CSV / Excel .xlsx / JSON, profile, mapping, validation, processing, downloads, remove with undo), Terminology Mapping, Patients, Identity Resolution, Review Queue, Transformation (7 FHIR resource types), Validation, API Exchange, Hospitals, Analytics, Audit & Privacy, Security Center, Settings (thresholds, idle timeout), Documentation (including the API contract for your FastAPI team).

## The browser is NOT the security boundary
Masking, step-up, role checks and audit writes here are UX. The backend must enforce: SSO + MFA, HTTP-only session cookies, CSRF, role checks on every request, masking at the API, per-hospital isolation, encryption, tamper-evident audit, private HAPI FHIR, server-side upload parsing, and an undo/revert endpoint for decisions.

## Verification
- `npm run typecheck` and `npm run build` pass.
- `npm run smoke` (needs the production server on :3055) drives the real built app in a simulated browser: login, masking, decision, unlink with step-up, reveal, lock, sign-out, admin thresholds, themes, session revoke.
- Excel read/write is covered by library-level tests only; the in-browser .xlsx download was not exercised in the simulated browser.
- NOT verified: visual layout on real devices, screen-reader behaviour, performance with real data. Please run a manual pass at 1440, 1024 and 390 px.
