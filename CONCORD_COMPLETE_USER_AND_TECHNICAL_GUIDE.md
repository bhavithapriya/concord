# CONCORD – COMPLETE APPLICATION USER GUIDE AND TECHNICAL EXPLANATION

**Document Scope:** Source-code-verified architecture, user manual, API/database/AI/FHIR trace, feature verification matrix, and M.Sc. Health Informatics & Analytics viva guide for the **CONCORD** Healthcare Interoperability & Patient Identity Platform.

> **Verification Note:** Every file path, route, function name, database table, and verification status in this guide is derived directly from the actual Concord repository and observed test/runtime results. Incomplete or unverified areas are documented transparently.

---

## Part 1 – What Concord Is and Why It Is Needed

### The Healthcare Problem Concord Solves
Hospitals rarely use the same Electronic Health Record (EHR) format or the same patient identifier:
- **Hospital A** may export encounter-level CSV files (`Patient_ID`, `Encounter_ID`, local diagnosis/procedure strings).
- **Hospital B** may export flat JSON patient records (`MRN`, phone numbers with different formatting, abbreviated names like `P. Sharma` vs `Priya Sharma`).

Because there is no universal national patient ID in many clinical settings, linking records across hospitals is risky:
- **False Positive (wrong merge):** Merging two different patients corrupts clinical histories and can cause life-threatening medication or allergy errors.
- **False Negative (missed link):** Failing to link the same patient hides allergies, chronic conditions, and recent encounters.

### How Concord Solves It
Concord is a **privacy-preserving healthcare interoperability and patient identity resolution platform** that:
1. **Ingests** heterogeneous hospital datasets (Hospital A CSV, Hospital B JSON) and normalizes them into a unified `CommonPatient` schema in **PostgreSQL**.
2. **Masks PII by default** and enforces **4-role RBAC** + **Argon2id + JWT** authentication.
3. **Evaluates cross-hospital identity candidates** using a **LangGraph AI workflow** backed by **OpenRouter (`nvidia/nemotron-3-ultra-550b-a55b:free`)** plus **deterministic clinical safety rules** (`decision_node`).
4. **Never auto-merges patient records** — uncertain cases (`REVIEW`) are routed to a **Human-in-the-Loop Review Queue**.
5. **Transforms resolved patients** into **HL7 FHIR R4** transaction Bundles and exchanges them with a **HAPI FHIR** server.
6. **Logs every sensitive operation** in a **PostgreSQL-backed, SHA-256 hash-chained audit trail**.

---

## Part 2 – Complete System Architecture

### High-Level Architecture Diagram

```
+-------------------------------------------------------------------------+
|                    USER BROWSER (Next.js 14 App Router)                 |
|  frontend/app/(app)/**   |  sessionStorage JWT   |  frontend/lib/api.ts |
+------------------------------------+------------------------------------+
                                     | HTTPS / REST JSON + Bearer JWT
                                     v
+-------------------------------------------------------------------------+
|                     FASTAPI BACKEND (backend/app/main.py)               |
|  Port 8000 | /api/v1/* | Pydantic Schemas | Argon2id + JWT | 4-Role RBAC|
+------+------------------------+-------------------------+---------------+
       |                        |                         |
       v                        v                         v
+--------------+     +----------------------+    +------------------------+
| POSTGRESQL   |     | LANGGRAPH AI ENGINE  |    | HAPI FHIR R4 SERVER    |
| SQLAlchemy + |     | ai/agent/graph.py    |    | fhir/hapi_client.py    |
| Alembic      |     | 5 Nodes -> OpenRouter|    | http://localhost:8080  |
| 15+ Tables   |     | NemotronLLM (:free)  |    | /fhir/metadata & Bundle|
+--------------+     +----------------------+    +------------------------+
```

### Repository Structure Overview

#### Frontend (`frontend/`)
- **Framework:** Next.js `14.2.15` (App Router), React, TypeScript, Tailwind CSS, Lucide icons.
- **App Routes (`frontend/app/`):**
  - Public: `/` (`page.tsx` – Landing Page), `/login` (`login/page.tsx`)
  - Protected App Shell (`frontend/app/(app)/layout.tsx`):
    - `/overview` – Overview Dashboard
    - `/ingestion` – Data Ingestion
    - `/terminology` – Terminology Mapping
    - `/patients` – Patients
    - `/resolution` – Identity Resolution *(note: route is `/resolution`, not `/identity`)*
    - `/review` – Review Queue
    - `/fhir/transformation` – FHIR Transformation
    - `/fhir/validation` – FHIR Validation
    - `/fhir/exchange` – API Exchange
    - `/hospitals` – Hospitals
    - `/analytics` – Analytics
    - `/audit` – Audit & Privacy
    - `/security` – Security Center
    - `/settings` – Settings
    - `/documentation` – Documentation *(linked/reachable)*
    - `/about` – About *(in sidebar `NAV`)*
- **Shared Components (`frontend/components/`):**
  - Layout: `AppShell.tsx`, `Sidebar.tsx`, `Topbar.tsx`, `PageHeader.tsx`, `MaskBar.tsx`
  - UI Design System: `StatCard.tsx`, `StatusBadge.tsx`, `Status.tsx`, `DataTable.tsx`, `ConfidenceMeter.tsx`, `HospitalCard.tsx`, `Modal.tsx`, `Toast.tsx`, `EmptyState.tsx`, `LoadingSkeleton.tsx`, `Skeleton.tsx`, `Placeholder.tsx`
  - Feature-Specific: `healthcare/Charts.tsx`, `healthcare/Case.tsx`, `security/Dialogs.tsx`, `settings/UserManagementSection.tsx`
- **Client State & Libraries (`frontend/lib/`):**
  - `api.ts` (all FastAPI HTTP calls, JWT `sessionStorage` management, `ApiError`)
  - `store.tsx` (`AppStoreProvider`, `useStore()`, `useMask()`, idle lock, step-up modal, reveal timer, toast)
  - `rbac.ts` (`ROLE_ROUTES`, `canAccessRoute()`, `requiredRolesForRoute()`)
  - `nav.ts` (`NAV` sidebar configuration)
  - `ingest.ts` (client-side CSV/JSON parsing and encounter-level pre-validation)
  - `mask.ts` (`maskName`, `maskDob`, `maskPhone`, `maskAddress`, `maskField`)

#### Backend (`backend/app/`)
- **Framework:** FastAPI (`backend/app/main.py`) with CORS enabled for `localhost:3000`/`3001` and `127.0.0.1:3000`/`3001`.
- **API Routers (`backend/app/api/v1/`):** All mounted under `/api/v1`:
  - `health.py`, `auth.py`, `patients.py`, `matching.py`, `reviews.py`, `fhir.py`, `ingestion.py`, `dashboard.py`, `audit.py`, `settings.py`, `terminology.py`, `hospitals.py`, `users.py`.
- **Core (`backend/app/core/`):**
  - `database.py`, `base.py`, `security.py`, `password.py`, `audit.py`, `masking.py`, `reveal.py`.
- **Services (`backend/app/services/`):**
  - `ingestion.py`, `data_ingestion.py`, `patient_ingestion.py`, `patient_mapper.py`, `clinical_repository.py`, `identity_resolution.py`, `ai_matching.py`, `workflow_service.py`, `fhir_service.py`, `dashboard_service.py`, `terminology_service.py`, `ground_truth.py`.
- **AI Layer (`ai/`):** `agent/graph.py`, `agent/state.py`, `nodes/*.py`, `llm/nemotron.py`, `llm/inference.py`, `llm/prompts.py`.
- **FHIR Layer (`fhir/`):** `hapi_client.py`, `validator.py`, `patient_transformer.py`, `encounter_transformer.py`, `condition_transformer.py`, `medication_transformer.py`, `observation_transformer.py`, `procedure_transformer.py`, `allergy_transformer.py`.

---

## Part 3 & Part 4 – Frontend Page-by-Page Explanation & Step-by-Step Guide

> **Global Note on `isMock` vs Live Mode:** Almost every page checks `isMock` from `frontend/lib/api.ts` (`export const isMock = !BASE`). When `NEXT_PUBLIC_API_BASE_URL` is configured (e.g., `http://127.0.0.1:8000` in `frontend/.env.local`), Concord runs in **Live Mode** against FastAPI and PostgreSQL.

### 1. Landing Page (`/`) — `frontend/app/page.tsx`
- **Purpose:** Public entry screen introducing Concord's interoperability hub.
- **What the user sees:** CONCORD logo, tagline *"Connect Hospitals. Match Patients. Share Securely."*, Hospital A/B/C connectivity diagram, 4 capability cards, and two buttons: **Get Started** (`/login`) and **Open Workspace** (`/overview`).
- **How to use it:** Click **Get Started** to sign in. (Clicking **Open Workspace** without a session redirects to `/login` via `(app)/layout.tsx`.)
- **Backend / DB / AI:** None (static prerendered page).
- **Next connected page:** `/login`.

### 2. Login Page (`/login`) — `frontend/app/login/page.tsx`
- **Purpose:** Authenticates users against PostgreSQL and obtains a JWT access token.
- **What the user sees:** Split-screen layout with security/interoperability visual on the left and a sign-in card on the right: Email input, Password input with show/hide eye toggle, **Sign In** button, and *"Protected by Role-Based Access Control"* badge. **No role selector** is shown because roles are database-authoritative.
- **How to use it:**
  1. Enter work email and password.
  2. Click **Sign In**.
- **Buttons & actions:** `handleSubmit` validates email format & non-empty password locally, then calls `signIn(email, password)` in `lib/store.tsx` -> `login()` in `lib/api.ts`.
- **Backend & DB:** `POST /api/v1/auth/login` (OAuth2 form-urlencoded `username`, `password`) -> verifies Argon2id hash in `users` table -> records `AuditEvent` -> returns `{ access_token, token_type }`. Frontend stores JWT in `window.sessionStorage` (`concord_access_token`) and calls `GET /api/v1/auth/me` to load `{ id, email, role, is_active }`.
- **AI involvement:** None.
- **Expected result:** Redirects to `/overview`. Inactive users or invalid credentials receive HTTP `401`/`403` error messages inline.
- **Next connected page:** `/overview`.

### 3. Overview (`/overview`) — `frontend/app/(app)/overview/page.tsx`
- **Purpose:** Executive & operational command center showing live PostgreSQL, matching, hospital, FHIR, and audit summaries.
- **Why Concord needs it:** Gives administrators, reviewers, operators, and auditors an immediate health snapshot without exposing raw PII.
- **What the user sees:**
  - KPI `StatCard`s (Unified Patients, Source Records, Pending Reviews, FHIR Resources)
  - Matching breakdown (`MATCH`, `REVIEW`, `NO_MATCH` + Feedback Logged)
  - Conditional **Pre-ingestion onboarding banner** when source records = 0
  - **Hospital Connectivity** cards (`HospitalCard`), **FHIR R4 Resource Counts**, **Pending Review Queue** preview, **Recent Audit Events**, and **System Health** panel (gated away from `Clinical Reviewer` via `SYSTEM_HEALTH_ROLES`).
- **How to use it:** Review counts; click **Refresh** or follow action links to `/ingestion`, `/review`, `/hospitals`, or `/fhir/exchange`.
- **Backend & DB:**
  - `GET /api/v1/dashboard/summary` -> `dashboard_service.get_dashboard_summary(db)` querying `concord_patients`, `patient_sources`, `match_results`, `review_records`, `feedback_records`, plus `fhir/hapi_client.py` counts.
  - `GET /api/v1/health/system` (Admin/Operator/Auditor only).
  - `GET /api/v1/reviews/pending?limit=5&offset=0`, `GET /api/v1/hospitals/`, `GET /api/v1/audit/?limit=5` (each gated by `canAccessRoute`).
  - Subscribes to `window` event `concord:reviews-updated` to auto-refresh when reviews change.
- **AI involvement:** Displays aggregated outcomes of LangGraph matching (`match_results`).
- **Next connected page:** `/ingestion`, `/resolution`, or `/review`.

### 4. Data Ingestion (`/ingestion`) — `frontend/app/(app)/ingestion/page.tsx`
- **Purpose:** Upload and validate Hospital A (CSV) and Hospital B (JSON) patient/clinical datasets into PostgreSQL.
- **Authorized roles:** `Administrator`, `Interoperability Operator`.
- **What the user sees:** File upload dropzone/picker, Hospital/Source selector (`Hospital A`, `Hospital B`), local pre-validation issue table (errors vs warnings), and the single primary **Add Dataset** button plus ingestion summary results.
- **How to use it:**
  1. Select source hospital (`Hospital A` or `Hospital B`).
  2. Choose a `.csv` (Hospital A) or `.json` (Hospital B) file.
  3. Click **Add Dataset** -> `frontend/lib/ingest.ts` runs local pre-validation (detecting encounter-level CSVs via `Patient_ID` + `Encounter_ID`, checking `(Patient_ID, Encounter_ID)` uniqueness, demographic consistency, and flat duplicate checks for Hospital B).
  4. If pre-validation passes, `api.ingestDataset(file, sourceSystem)` uploads `multipart/form-data`.
- **Backend & DB:** `POST /api/v1/ingestion/` -> parses CSV/JSON, normalizes records via `patient_mapper.py`, persists `ConcordPatient`, `PatientSource`, and clinical tables (`encounters`, `conditions`, `medications`, `observations`, `vital_signs`, `procedures`, `allergies`), skips duplicate source records idempotently, updates `HospitalRegistry.last_successful_exchange` in the same transaction, and records an audit event (`INGESTION_COMPLETED`, `INGESTION_DUPLICATE_ONLY`, or `INGESTION_FAILED`).
- **AI involvement:** None during ingestion.
- **Expected result:** Shows processed, skipped, rejected counts and clinical record counts; refreshes dashboard summary.
- **Next connected page:** `/patients`, `/terminology`, or `/resolution`.

### 5. Terminology Mapping (`/terminology`) — `frontend/app/(app)/terminology/page.tsx`
- **Purpose:** Manage local-to-standard clinical code mappings (`SNOMED CT`, `LOINC`, `ICD-10`, `RxNorm`, `UCUM`) and inspect unmapped codes.
- **Authorized roles:** Read: `Administrator`, `Clinical Reviewer`, `Interoperability Operator`; Write/Validate: `Administrator`, `Clinical Reviewer`, `Interoperability Operator` (per `terminology.py` role dependencies).
- **What the user sees:** Domain filter (`Condition`, `Lab`, `Medication`, `Procedure`, `Allergy`, `VitalSign`), Status filter (`pending`, `approved`, `corrected`, `rejected`, `unmapped`), search box, Unmapped Codes list, Mappings table, **Create Mapping** / **Edit** / **Validate** / **Reject** modals, and Mapping History drawer/panel.
- **How to use it:** Filter mappings or click an unmapped code to prefill **Create Mapping**, enter target standard code/display, save, then validate/approve.
- **Backend & DB:** `GET /api/v1/terminology/`, `GET /api/v1/terminology/unmapped`, `GET /api/v1/terminology/{id}/history`, `POST /api/v1/terminology/`, `PATCH /api/v1/terminology/{id}`, `POST /api/v1/terminology/{id}/validate` -> `terminology_mappings` and `terminology_mapping_history` tables.
- **AI involvement:** None directly in this router (human-curated mappings).
- **Next connected page:** `/fhir/transformation`.

### 6. Patients (`/patients`) — `frontend/app/(app)/patients/page.tsx`
- **Purpose:** Search, filter, paginate, inspect, and temporarily reveal PII for unified Concord patients.
- **Authorized roles:** All 4 roles (`Administrator`, `Clinical Reviewer`, `Interoperability Operator`, `Auditor`).
- **What the user sees:** Search bar, Hospital/source filter, pagination controls, patient `DataTable` (with masked Name, DOB, Phone, Address via `lib/mask.ts` when PII reveal is inactive), and a **Patient Detail** panel/modal showing demographics and linked source records.
- **How to use it:**
  1. Search or paginate through patients.
  2. Click a patient row to view details (`GET /api/v1/patients/{id}`).
  3. To unmask PII (if permitted), use the **Reveal** control in `MaskBar` with a clinical justification (`POST /api/v1/patients/reveal` — backend authorizes `Administrator` and `Clinical Reviewer` for reveal grants).
- **Backend & DB:** `GET /api/v1/patients/?limit=50&offset=0`, `GET /api/v1/patients/{id}`, `GET /api/v1/patients/sources/list`, `POST /api/v1/patients/reveal`, `POST /api/v1/patients/reveal/hide` -> `concord_patients`, `patient_sources`, and `audit_events`.
- **AI involvement:** Displays matching status where linked; does not invoke LangGraph.
- **Next connected page:** `/resolution` or `/fhir/transformation`.

### 7. Identity Resolution (`/resolution`) — `frontend/app/(app)/resolution/page.tsx`
*(Note: The route is `/resolution`, matching the sidebar label "Identity Resolution". There is no `/identity` route.)*
- **Purpose:** Select two patient source records from different hospitals (e.g., Hospital A and Hospital B) and run AI-assisted identity matching.
- **Authorized roles:** `Administrator`, `Clinical Reviewer`.
- **What the user sees:** Source A selector (`Hospital A`), Source B selector (`Hospital B`), **Run Identity Matching** button, and result card showing `MATCH` / `NO_MATCH` / `REVIEW` `StatusBadge`, `ConfidenceMeter`, matched fields, conflicting fields, LLM reasoning (`llm_reason`), and a link to `/review` when `REVIEW` is returned.
- **How to use it:**
  1. Choose a Hospital A source record and a Hospital B source record.
  2. Click **Run Identity Matching**.
  3. Inspect field comparison, confidence, and AI reasoning. If `REVIEW`, navigate to `/review`.
- **Backend & DB:**
  - `GET /api/v1/patients/sources/list?source_system=Hospital+A` & `Hospital+B`.
  - `POST /api/v1/matching/run` with `{ patient_a_id, patient_b_id }` -> `identity_resolution.py` -> `ai_matching.run_patient_matching()` -> invokes **LangGraph** (`ai/agent/graph.py`) -> persists `MatchResult` in `match_results` (and creates `ReviewRecord` in `review_records` if decision is `REVIEW`).
- **AI involvement:** **Yes** — invokes the 5-node LangGraph workflow + `NemotronLLM` via OpenRouter.
- **Expected result:** Displays `MATCH`, `NO_MATCH`, or `REVIEW` without auto-merging `concord_patients`.
- **Next connected page:** `/review` (for `REVIEW` cases) or `/fhir/transformation` (for resolved patients).

### 8. Review Queue (`/review`) — `frontend/app/(app)/review/page.tsx`
- **Purpose:** Human-in-the-loop review workbench for uncertain (`REVIEW`) identity matches.
- **Authorized roles:** `Administrator`, `Clinical Reviewer`.
- **What the user sees:** Pending review queue list, case detail view with side-by-side masked/revealed patient A & B demographics, confidence score, matched/conflicting fields, LLM reasoning, **Approve Match (`MATCH`)** and **Reject Match (`NO_MATCH`)** buttons, and a Reviewer Feedback form/list.
- **How to use it:**
  1. Select a pending case from the queue (`GET /api/v1/reviews/pending`).
  2. Inspect evidence and optionally reveal PII with justification.
  3. Click **Confirm Match** (`MATCH`) or **Reject Match** (`NO_MATCH`).
  4. Optionally submit feedback (`feedback_type`, `feedback_text`).
- **Backend & DB:**
  - `GET /api/v1/reviews/pending?limit=50&offset=0`
  - `GET /api/v1/patients/{concord_patient_id_a}` & `b`
  - `POST /api/v1/reviews/{match_result_id}/decision` (`{ human_decision: "MATCH" | "NO_MATCH" }`) -> updates `review_records` (`human_decision`, `reviewer` bound to authenticated user email, `review_status = "COMPLETED"`, `reviewed_at`) and writes an `AuditEvent`.
  - `POST /api/v1/reviews/{review_id}/feedback` & `GET /api/v1/reviews/{review_id}/feedback` -> `feedback_records`.
- **AI involvement:** Displays prior LangGraph output; human decision is authoritative.
- **Next connected page:** `/fhir/transformation`.

### 9. FHIR Transformation (`/fhir/transformation`) — `frontend/app/(app)/fhir/transformation/page.tsx`
- **Purpose:** Convert a resolved Concord patient and their clinical records into FHIR R4 resources, validate the Bundle, and submit it to HAPI FHIR.
- **Authorized roles:** `Administrator`, `Interoperability Operator`.
- **What the user sees:** Patient search/dropdown, Supported Resources list (`Patient`, `Encounter`, `Condition`, `MedicationRequest`, `Observation`, `Procedure`, `AllergyIntolerance`), **Convert & Submit to HAPI FHIR** button with confirmation `Modal`, generated FHIR JSON/resource summary, and HAPI submission status/IDs or validation/HAPI errors.
- **How to use it:**
  1. Select a patient (must have no unresolved `REVIEW` matches).
  2. Click convert and confirm in the modal.
  3. Inspect generated FHIR resources and HAPI response IDs.
- **Backend & DB:** `POST /api/v1/fhir/convert/{patient_id}` -> checks unresolved `REVIEW` blocks -> `fhir_service.patient_model_to_common(patient, db)` -> transforms all 7 resource types -> `validate_fhir_bundle()` -> `execute_transaction_bundle()` to `HAPI_FHIR_BASE_URL` -> records `AuditEvent`.
- **AI involvement:** None.
- **Next connected page:** `/fhir/exchange`.

### 10. FHIR Validation (`/fhir/validation`) — `frontend/app/(app)/fhir/validation/page.tsx`
- **Purpose:** Explains FHIR validation behavior in Live Mode.
- **Important Implementation Fact:** Live Mode explicitly states *"No standalone validation endpoint"* — `backend/app/api/v1/fhir.py` validates generated clinical resources inside `POST /api/v1/fhir/convert/{patient_id}` (`validate_fhir_bundle`) and does not expose a separate read-only validation route. Clicking **Open Transformation** navigates to `/fhir/transformation`.

### 11. API Exchange (`/fhir/exchange`) — `frontend/app/(app)/fhir/exchange/page.tsx`
- **Purpose:** Displays live FastAPI connectivity, HAPI FHIR R4 status/resource counts, grouped endpoint reference, and a link to FastAPI Swagger UI (`/docs`).
- **Authorized roles:** `Administrator`, `Interoperability Operator`.
- **Backend & DB:** Calls `GET /api/v1/dashboard/summary` and `GET /api/v1/health/system` (role-gated).
- **Note on displayed path:** Line 65 lists `/api/v1/fhir/convert-patient/{id}` in the static reference table, whereas the actual backend route in `backend/app/api/v1/fhir.py` is `POST /api/v1/fhir/convert/{patient_id}`.

### 12. Hospitals (`/hospitals`) — `frontend/app/(app)/hospitals/page.tsx`
- **Purpose:** Manage registered hospital nodes, view source-system mappings, ingested patient counts, and `last_successful_exchange` timestamps.
- **Authorized roles:** `Administrator`, `Interoperability Operator` (with `GET /api/v1/hospitals/` accessible to all 4 authenticated roles).
- **What the user sees:** Summary KPIs, search/filter, `HospitalCard` grid/list, Hospital Detail view, and (for Admin/Operator) **Add Hospital** / **Edit** / **Activate/Deactivate** actions.
- **Backend & DB:** `GET /api/v1/hospitals/`, `POST /api/v1/hospitals/`, `PATCH /api/v1/hospitals/{hospital_id}` -> `hospital_registry` joined/counted against `patient_sources` using normalized `.strip().casefold()` `source_system` matching. Note: CSV ingestion updates `last_successful_exchange` without marking a hospital `Connected`.

### 13. Analytics (`/analytics`) — `frontend/app/(app)/analytics/page.tsx`
- **Purpose:** Visualize PostgreSQL-backed patient, matching, review, hospital, and FHIR R4 metrics.
- **Authorized roles:** `Administrator`, `Auditor`.
- **What the user sees:** Overview KPIs, MATCH/NO_MATCH/REVIEW distribution charts (`components/healthcare/Charts.tsx`), hospital ingestion metrics, and FHIR resource counts by type.
- **Backend & DB:** `GET /api/v1/dashboard/summary` and `GET /api/v1/hospitals/`.

### 14. Audit & Privacy (`/audit`) — `frontend/app/(app)/audit/page.tsx`
- **Purpose:** Explore tamper-evident audit logs and run SHA-256 hash-chain verification.
- **Authorized roles:** `Administrator`, `Auditor` (read-only for Auditor).
- **What the user sees:** Security KPIs (total, success, failed/denied events), searchable/filterable audit table, event detail modal (secrets redacted), and **Verify Hash Chain** button.
- **Backend & DB:** `GET /api/v1/audit/` and `GET /api/v1/audit/verify` -> `audit_events` table via `backend/app/core/audit.py`.

### 15. Security Center (`/security`) — `frontend/app/(app)/security/page.tsx`
- **Purpose:** Displays active session summary, idle timeout, masking status, and recent security events (for Administrators via `GET /api/v1/audit/`). Note: Multi-session table/revocation is only rendered in `isMock` mode (`{isMock && ...}`) because FastAPI issues stateless JWTs with `token_version` rather than a server-side session list endpoint.

### 16. Settings (`/settings`) — `frontend/app/(app)/settings/page.tsx`
- **Purpose:** Displays account profile/role, PII masking status, theme/idle preferences, matching thresholds, and **Administrator-only User Management**.
- **Authorized roles:** `Administrator` (per `rbac.ts` for `/settings`).
- **Backend & DB:**
  - Thresholds: `GET /api/v1/settings/thresholds`, `PUT /api/v1/settings/thresholds`.
  - User Management (`components/settings/UserManagementSection.tsx`): `GET /api/v1/users/`, `POST /api/v1/users/`, `PATCH /api/v1/users/{id}/role`, `PATCH /api/v1/users/{id}/status`, `POST /api/v1/users/{id}/reset-password` -> `users` table + `audit_events`.

### 17. Documentation (`/documentation`) & About (`/about`)
- `/documentation` (`frontend/app/(app)/documentation/page.tsx`): Searchable 13-section technical documentation viewer covering architecture, RBAC, workflows, API reference, and known limitations.
- `/about` (`frontend/app/(app)/about/page.tsx`): Sidebar-linked overview of Concord concepts, roles, keyboard shortcuts (`Ctrl+K`), and design limits.

---

## Part 5 – Frontend-to-Backend Communication

### How Requests Flow
1. **Base URL Configuration:** `frontend/.env.local` sets `NEXT_PUBLIC_API_BASE_URL` (read in `frontend/lib/api.ts`, normalized to end with `/api/v1`).
2. **Token Storage & Attachment:** `login()` posts form-urlencoded credentials to `/api/v1/auth/login`, saves the JWT in `window.sessionStorage` (`concord_access_token`) while clearing legacy `localStorage`, and `getAuthToken()` checks `isJwtValidAndUnexpired(token)` before `req()`, `termFetch()`, and `hospFetch()` attach `Authorization: Bearer <token>`.
3. **401 Handling:** Any HTTP `401` clears `sessionStorage` and dispatches `window` event `concord:unauthorized`, signing the user out in `AppStoreProvider`.
4. **FastAPI Validation & DB Sessions:** FastAPI validates request payloads using Pydantic v2 schemas (`backend/app/schemas/*.py`), enforces auth/RBAC via `Depends(get_current_active_user)` or `Depends(require_roles(...))` (`backend/app/core/security.py`), and injects a SQLAlchemy `Session` via `Depends(get_db)` (`backend/app/core/database.py`).

### Sequence Diagram: Data Ingestion
```
User (/ingestion)       lib/ingest.ts        FastAPI (/ingestion/)      PostgreSQL
       |                      |                       |                     |
  Select CSV/JSON             |                       |                     |
  Click "Add Dataset" ------->|                       |                     |
                       Pre-validate rows              |                     |
                       (Patient+Encounter)            |                     |
                              |-- multipart POST ---->|                     |
                                                 Validate & map             |
                                                 (CommonPatient)            |
                                                      |--- INSERT/SKIP ---->|
                                                      |    ConcordPatient,  |
                                                      |    PatientSource,   |
                                                      |    Clinical tables, |
                                                      |    HospitalRegistry |
                                                      |    & AuditEvent     |
                              |<-- IngestionResponse -|                     |
  Display counts & summary <--|
```

### Sequence Diagram: Identity Resolution & Human Review
```
User (/resolution)    FastAPI (/matching/run)    LangGraph (ai/agent/graph.py)    OpenRouter      PostgreSQL
       |                        |                              |                      |               |
  Select A & B, Click Run ----->|                              |                      |               |
                         Load A & B sources                    |                      |               |
                                |--- graph.invoke(state) ----->|                      |               |
                                                        1. identity_resolution_node   |               |
                                                        2. evidence_node              |               |
                                                        3. ai_agent_node ------------>|               |
                                                                               NemotronLLM            |
                                                        4. decision_node <------------|               |
                                                        5. (if REVIEW) human_review_node              |
                                |<-- state + decision ---------|                                      |
                                |--- Save MatchResult (+ ReviewRecord if REVIEW) -------------------->|
  Display MATCH/NO_MATCH/REVIEW |
  If REVIEW -> User opens /review -> POST /reviews/{id}/decision -> Update ReviewRecord & AuditEvent
```

---

## Part 6 – Database Architecture (PostgreSQL + SQLAlchemy + Alembic)

| Table Name | Model (`backend/app/models/`) | Purpose & Key Relationships |
| :--- | :--- | :--- |
| `users` | `User` (`user.py`) | User accounts, Argon2id `hashed_password`, `role`, `is_active`, `token_version` (for JWT invalidation). |
| `concord_patients` | `ConcordPatient` (`patient.py`) | Unified patient entity (`concord_patient_id` UUID PK) and demographics. |
| `patient_sources` | `PatientSource` (`patient_source.py`) | Links `source_record_id` + `(source_system, source_patient_id)` via FK to `concord_patients.concord_patient_id`. |
| `encounters`, `conditions`, `medications`, `observations`, `vital_signs`, `procedures`, `allergies` | `clinical.py` | 7 clinical tables each referencing `concord_patients.concord_patient_id` via ForeignKey. |
| `match_results` | `MatchResult` (`match_result.py`) | Stores `source_a_record_id` & `source_b_record_id` (FK -> `patient_sources`), `decision`, `confidence`, `matched_fields`, `conflicting_fields`, `reason`. |
| `review_records` | `ReviewRecord` (`review_record.py`) | Stores human review queue items with unique FK `match_result_id` -> `match_results.match_result_id`, `human_decision`, `reviewer`, `review_status`. |
| `feedback_records` | `FeedbackRecord` (`feedback_record.py`) | Stores reviewer feedback (`review_id` FK -> `review_records.review_id`). |
| `hospital_registry` | `HospitalRegistry` (`hospital.py`) | Registered hospitals, `source_system`, `status`, `fhir_endpoint`, `last_successful_exchange`. |
| `terminology_mappings` & `terminology_mapping_history` | `terminology.py` | Local-to-standard code mappings and change history (`CASCADE` FK). |
| `audit_events` | `AuditEvent` (`audit.py`) | Append-only SHA-256 hash-chained log (`previous_hash`, `record_hash`, `details` JSONB). |

---

## Part 7 – AI and LangGraph Workflow

Implemented in `ai/agent/graph.py` (`StateGraph(PatientMatchingState)`):
1. **`identity_resolution_node` (`ai/nodes/identity_resolution_node.py`):** Normalizes 9 `IDENTITY_FIELDS` (`first_name`, `last_name`, `middle_name`, `date_of_birth`, `gender`, `phone`, `email`, `address`, `postal_code`) and compares A vs B (`True` = match, `False` = conflict, `None` = unknown/missing).
2. **`evidence_node` (`ai/nodes/evidence_node.py`):** Converts field comparisons into structured natural-language evidence strings.
3. **`ai_agent_node` (`ai/nodes/ai_agent_node.py`):** Builds a prompt via `build_patient_matching_prompt()` and calls `NemotronLLM()` (`ai/llm/nemotron.py` -> `https://openrouter.ai/api/v1/chat/completions` using `nvidia/nemotron-3-ultra-550b-a55b:free` and `OPENROUTER_API_KEY`). Parses `Decision:`, `Confidence:` (`0.0–1.0`), and `Reason:`. If the LLM fails or returns malformed output, it safely falls back to `REVIEW` (`confidence: 0.0`).
4. **`decision_node` (`ai/nodes/decision_node.py`):** Enforces deterministic clinical safety rules on top of the LLM output:
   - Preserves `REVIEW` if LLM failed/invalid.
   - `NO_MATCH` only when `first_name` + `last_name` conflict AND `date_of_birth` conflicts.
   - `MATCH` only when `first_name`, `last_name`, `date_of_birth` match AND (`phone` or `email` matches) AND **zero** fields conflict.
   - All other cases route to `REVIEW`.
5. **`human_review_node` (`ai/nodes/human_review_node.py`):** Sets `final_decision = None`, `awaiting_human_review = True`, `review_status = "PENDING"` when `route_decision()` returns `"REVIEW"`.

---

## Part 8 – FHIR Interoperability

1. **Common Schema Extraction:** `fhir_service.patient_model_to_common(patient, db)` loads the `ConcordPatient` and all 7 clinical tables from PostgreSQL into `CommonPatient`.
2. **Review Safety Gate:** `POST /api/v1/fhir/convert/{patient_id}` (`backend/app/api/v1/fhir.py`) blocks conversion if the patient's source records have any unresolved `REVIEW` match lacking a `human_decision`.
3. **Supported FHIR R4 Resources (`fhir/*_transformer.py`):**
   - `Patient`, `Encounter`, `Condition`, `MedicationRequest`, `Observation`, `Procedure`, `AllergyIntolerance`.
4. **Bundle Validation & Submission:** Resources are assembled into a FHIR `transaction` `Bundle`, validated by `validate_fhir_bundle()` (`fhir/validator.py`), and submitted in one atomic HTTP `POST` via `execute_transaction_bundle()` (`fhir/hapi_client.py`) to `HAPI_FHIR_BASE_URL` (`http://localhost:8080/fhir`).

---

## Part 9 – Security, Privacy, and Audit

- **Password Hashing:** Argon2id (`backend/app/core/password.py`).
- **Authentication:** OAuth2 password flow issuing HS256 JWTs with required `sub` (string user ID), `tv` (`token_version` int), and `exp` (`backend/app/core/security.py`).
- **4-Role RBAC:** `Administrator`, `Clinical Reviewer`, `Interoperability Operator`, `Auditor` — enforced both on backend routes (`require_roles(...)`) and in frontend navigation (`frontend/lib/rbac.ts`).
- **PII Masking & Reveal Grants:** Patients are masked by default (`backend/app/core/masking.py` & `frontend/lib/mask.ts`). Temporary reveals (`POST /api/v1/patients/reveal`) require justification, are time-limited, and are audited (`backend/app/core/reveal.py`).
- **Tamper-Evident Audit Logging (`backend/app/core/audit.py`):**
  - Persisted in PostgreSQL `audit_events`.
  - Uses PostgreSQL transaction-scoped advisory locking (`pg_advisory_xact_lock`) for multi-process concurrency safety.
  - Redacts keys matching `password`, `hash`, `secret`, `token`, `jwt`, `key` to `[REDACTED]`.
  - Computes SHA-256 `record_hash` chained over `previous_hash` + event fields; `verify_audit_integrity()` detects any tampered or deleted rows.

---

## Part 10 – Complete End-to-End Patient Matching Example (Synthetic Walkthrough)

*(Using synthetic sample data only — no real patient records)*

1. **Ingest:** An `Interoperability Operator` uploads `hospital_a.csv` (`Patient_ID = HOSP-A-001`, `Priya Sharma`, DOB `2002-04-12`, Phone `+91 98765 47210`, plus Encounter/Condition rows) and `hospital_b.json` (`P. Sharma`, DOB `2002-04-12`, Phone `9876547210`, different address).
2. **Normalize & Match:** A `Clinical Reviewer` opens `/resolution`, selects both sources, and clicks **Run Identity Matching** (`POST /api/v1/matching/run`).
   - `identity_resolution_node` normalizes names/phones/DOB (`first_name`: conflict `priya` vs `p`, `last_name`: match `sharma`, `date_of_birth`: match, `phone`: match).
   - `ai_agent_node` sends comparison + evidence to OpenRouter (`NemotronLLM`) and receives structured reasoning.
   - `decision_node` sees `first_name` is not an exact match, so it safely routes to **`REVIEW`** (`awaiting_human_review = True`).
3. **Human Review:** Reviewer opens `/review`, inspects side-by-side masked records (and optionally triggers a 5-minute justified PII reveal), confirms **`MATCH`** (`POST /api/v1/reviews/{match_result_id}/decision`), and logs an `AuditEvent`.
4. **FHIR Export:** Operator opens `/fhir/transformation`, selects the resolved patient, and runs `POST /api/v1/fhir/convert/{patient_id}`. Concord transforms `Patient` + clinical resources, validates the transaction Bundle, submits it to HAPI FHIR, and returns the assigned HAPI resource IDs.

---

## Part 11 – Features That Are Working, Incomplete, or Unverified

| Feature | Classification | Supporting Evidence |
| :--- | :--- | :--- |
| TypeScript & Next.js Production Build (`21/21` routes) | **IMPLEMENTED AND VERIFIED** | `tsc --noEmit` exit 0; `next build` exit 0 (`21/21` static pages). |
| Frontend Unit & Contract Tests (`38/38`) | **IMPLEMENTED AND VERIFIED** | `node --test frontend/tests/*.test.js` passed `38/38`. |
| Auth (Argon2id + JWT `sub`/`tv`) & 4-Role RBAC | **IMPLEMENTED AND VERIFIED** | Verified in `tests/`, `backend/tests/test_auth.py`, `test_task13_phase3b_audit_rbac.py`. |
| Hospital A CSV & Hospital B JSON Ingestion + Sync | **IMPLEMENTED AND VERIFIED** | Verified in `tests/test_ingestion_api.py`, `frontend/tests/ingestion-workflow.test.js`. |
| PostgreSQL Persistent Hash-Chained Audit | **IMPLEMENTED AND VERIFIED** | Verified in `tests/test_audit_pg.py` (including tamper/delete detection & multi-process concurrency). |
| LangGraph + OpenRouter (`NemotronLLM`) Matching | **IMPLEMENTED AND VERIFIED** | `test_nemotron_graph.py`, `test_match_case.py`, `test_ai_verification.py`, `test_openrouter.py` passed live. |
| FHIR R4 Transformation, Validation & HAPI Exchange | **IMPLEMENTED AND VERIFIED** | `-m integration` with `HAPI_REQUIRED=1` passed; live HAPI `/fhir/metadata` HTTP `200` (`87` Patient resources). |
| Terminology Mapping CRUD & History | **IMPLEMENTED AND VERIFIED** | Verified in `tests/test_terminology_api.py` and `/terminology` page. |
| Interactive Browser Click-Through UI QA | **IMPLEMENTED BUT NOT TESTED** | All 13 Next.js routes return HTTP `200`, but Chrome `DevToolsActivePort` was unavailable for live click-through automation. |
| Standalone FHIR Validation Endpoint | **FRONTEND ONLY (Notice) / PARTIALLY IMPLEMENTED** | `/fhir/validation` informs users that validation runs inside `POST /api/v1/fhir/convert/{patient_id}` rather than a standalone endpoint. |
| Multi-Session Management & Revocation | **PLACEHOLDER / MOCK DATA** | In `/security`, the active-sessions table and revoke button only render when `isMock` is true; live mode uses stateless JWTs with `token_version`. |
| Legacy `LingLLM` (`ai/llm/ling.py`) & `QwenLLM` (`ai/llm/qwen.py`) Adapters | **BLOCKED BY CONFIGURATION** | Unused by the active backend; their `:free` OpenRouter slugs return HTTP `404` (`test_ling.py`, `test_qwen_adapter.py`). |
| Hospital-Level Tenant Isolation & App-Level Rate Limiting | **NOT IMPLEMENTED** | Documented transparently in `/documentation` and project limitation reports. |
| Database-Level Audit Immutability Triggers | **NOT IMPLEMENTED** | App-layer append-only + SHA-256 hash-chain tamper detection are implemented; DB-level triggers/permissions are not enforced. |

---

## Part 12 – Technical Viva Questions and Answers

1. **Q: Why doesn't Concord automatically merge patients when the LLM returns `MATCH`?**
   **A:** In clinical informatics, a false-positive merge corrupts medical histories. Concord persists `MatchResult` decisions and requires explicit human oversight for `REVIEW` cases (`decision_node` + `human_review_node`) rather than destructively overwriting `concord_patients`.
2. **Q: How do you prevent the LLM from hallucinating an unsafe `MATCH`?**
   **A:** `ai_agent_node` parses `Decision`/`Confidence`/`Reason` with strict bounds and falls back to `REVIEW` on errors; then `decision_node` applies deterministic safety rules requiring `first_name`, `last_name`, `date_of_birth`, and `phone`/`email` matches with **zero** conflicting fields before allowing `MATCH`.
3. **Q: Why did Hospital A's CSV originally show duplicate Source ID errors, and how was it fixed?**
   **A:** `hospital_a.csv` is encounter-level (multiple clinical encounters per `Patient_ID`). `frontend/lib/ingest.ts` and the backend ingestion service group rows by `Patient_ID`, validate `(Patient_ID, Encounter_ID)` uniqueness, and preserve all clinical records without generating random patient IDs.
4. **Q: How is the audit trail protected against tampering and multi-process race conditions?**
   **A:** `backend/app/core/audit.py` stores events in PostgreSQL `audit_events` using `pg_advisory_xact_lock` so concurrent workers serialize `previous_hash` -> `record_hash` SHA-256 chaining, redacts secrets, and exposes `GET /api/v1/audit/verify` to detect edits or deletions.
5. **Q: How does Concord enforce RBAC and PII privacy?**
   **A:** FastAPI verifies Argon2id passwords, issues JWTs with `sub` and `token_version` (`tv`), enforces `require_roles(...)` per endpoint, masks patient PII by default (`masking.py`), and logs time-limited reveal grants (`reveal.py`).
6. **Q: Why does Concord use `fhir/hapi_client.py` behind FastAPI instead of calling HAPI FHIR from Next.js?**
   **A:** Keeping HAPI FHIR private behind FastAPI ensures JWT auth, RBAC, unresolved-review safety checks, Bundle validation, and audit logging cannot be bypassed from the browser.
