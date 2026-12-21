# CONCORD — Healthcare Interoperability & Patient Identity Platform

## 1. Project Overview
**CONCORD** is a privacy-preserving healthcare interoperability and patient identity resolution platform built with **Next.js 14**, **FastAPI**, **PostgreSQL**, **LangGraph**, **OpenRouter**, and **HL7 FHIR R4 (HAPI FHIR)**. It enables healthcare organizations to ingest heterogeneous hospital patient datasets, resolve cross-hospital patient identities with human-in-the-loop oversight, transform clinical records to FHIR R4, and maintain a tamper-evident audit trail.

> **Synthetic Data Notice:** All datasets in `data/synthetic/` are synthetic. Do not use this development setup with real protected health information (PHI) or production clinical data.

---

## 2. Problem Statement
Hospitals store patient records in incompatible schemas and local identifiers (for example, encounter-level CSV exports vs. flat JSON patient records) without a shared universal patient ID. Naive automated merging risks **false-positive merges** (corrupting clinical histories), while missed links cause **fragmented care**.

---

## 3. Objectives
- Ingest and normalize multi-hospital datasets (Hospital A CSV, Hospital B JSON) into a unified `CommonPatient` schema in PostgreSQL.
- Perform cross-hospital identity resolution using a **LangGraph** workflow (`NemotronLLM` via OpenRouter) paired with deterministic clinical safety rules.
- Route uncertain matches (`REVIEW`) to a **Human Review Queue** rather than auto-merging records.
- Transform resolved patients and 7 clinical resource types into **HL7 FHIR R4** transaction Bundles and exchange them with **HAPI FHIR**.
- Enforce **Argon2id** password hashing, **JWT** authentication, **4-role RBAC**, default **PII masking** with justified temporary reveals, and **SHA-256 hash-chained audit logging**.

---

## 4. System Architecture
```
+-------------------------------------------------------------------+
|                Next.js 14 Frontend (Port 3000)                    |
|   App Router | TypeScript | Tailwind CSS | sessionStorage JWT     |
+---------------------------------+---------------------------------+
                                  | REST JSON + Bearer JWT
                                  v
+-------------------------------------------------------------------+
|                 FastAPI Backend (Port 8000)                       |
|  /api/v1/* | Pydantic Validation | Argon2id + JWT | 4-Role RBAC   |
+-------+-------------------------+-------------------------+-------+
        |                         |                         |
        v                         v                         v
+---------------+     +-----------------------+    +----------------+
| PostgreSQL 16 |     | LangGraph AI Workflow |    | HAPI FHIR R4   |
| SQLAlchemy +  |     | ai/agent/graph.py     |    | Port 8080      |
| Alembic       |     | 5 Nodes -> OpenRouter |    | /fhir/metadata |
+---------------+     +-----------------------+    +----------------+
```

---

## 5. Main Features
- **Landing & Auth (`/`, `/login`):** Split-screen login backed by FastAPI OAuth2 + Argon2id + database-authoritative roles.
- **Overview & Analytics (`/overview`, `/analytics`):** Live PostgreSQL KPIs, hospital connectivity cards, matching distributions, and FHIR resource counts.
- **Data Ingestion (`/ingestion`):** Encounter-level Hospital A CSV grouping (`Patient_ID`, `(Patient_ID, Encounter_ID)`) and Hospital B JSON ingestion with idempotent duplicate skipping and `HospitalRegistry` sync timestamps.
- **Terminology Mapping (`/terminology`):** Local-to-standard mapping (`SNOMED CT`, `LOINC`, `ICD-10`, `RxNorm`, `UCUM`), unmapped code discovery, validation, and mapping history.
- **Patients & PII Masking (`/patients`):** Searchable/paginated patient directory with default PII masking and audited, time-limited reveal grants.
- **Identity Resolution & Review Queue (`/resolution`, `/review`):** LangGraph cross-hospital matching (`MATCH`, `NO_MATCH`, `REVIEW`) with confidence scores, field evidence, human approve/reject workflow, and reviewer feedback.
- **FHIR R4 & API Exchange (`/fhir/transformation`, `/fhir/validation`, `/fhir/exchange`):** Conversion of resolved patients into 7 FHIR R4 resources (`Patient`, `Encounter`, `Condition`, `MedicationRequest`, `Observation`, `Procedure`, `AllergyIntolerance`), Bundle validation, and atomic HAPI FHIR transaction submission.
- **Hospitals, Audit, Security & Settings (`/hospitals`, `/audit`, `/security`, `/settings`, `/documentation`, `/about`):** Hospital registry management, SHA-256 hash-chained audit explorer + integrity verification, admin user management, and matching thresholds.

---

## 6. Technology Stack
- **Frontend:** Next.js `14.2.15`, React `18.3.1`, TypeScript `5.6.3`, Tailwind CSS `3.4.14`, Lucide React
- **Backend:** FastAPI, SQLAlchemy `2.x`, Alembic, Pydantic `2.x`, Uvicorn
- **Database:** PostgreSQL `16.4` (`psycopg` v3)
- **AI / Orchestration:** LangGraph (`StateGraph`), OpenRouter API (`nvidia/nemotron-3-ultra-550b-a55b:free`)
- **Healthcare Standards:** HL7 FHIR R4, HAPI FHIR (`hapiproject/hapi:v8.12.0-2`)
- **Security:** Argon2id (`argon2-cffi`), PyJWT (`HS256` with `sub` + `token_version`), Content Security Policy (`next.config.mjs`)

---

## 7. Repository Structure
```
concord/
├── ai/                     # LangGraph workflow, nodes, OpenRouter LLM clients, evaluation
├── backend/
│   ├── alembic/            # Database schema migrations
│   ├── app/
│   │   ├── api/v1/         # FastAPI routers (auth, patients, matching, reviews, fhir, etc.)
│   │   ├── core/           # Database, security/RBAC, masking, reveal, hash-chained audit
│   │   ├── models/         # SQLAlchemy ORM models
│   │   ├── schemas/        # Pydantic request/response schemas
│   │   └── services/       # Business logic (ingestion, matching, FHIR, dashboard)
│   └── tests/              # Isolated SQLite security/auth/masking tests
├── data/
│   ├── synthetic/          # Synthetic Hospital A CSV, Hospital B JSON, edge-case & demo datasets
│   ├── terminology/        # ICD-10, LOINC, RxNorm, SNOMED CT, UCUM reference CSVs
│   ├── ground_truth/       # Ground-truth evaluation pairs
│   └── scripts/            # Dataset generation, normalization, and validation scripts
├── docs/                   # Architecture and module documentation
├── fhir/                   # FHIR R4 resource transformers, Bundle validator, HAPI client
├── frontend/
│   ├── app/                # Next.js App Router pages
│   ├── components/         # Shared UI and layout components
│   ├── lib/                # API client, RBAC, store, masking, ingestion pre-validation
│   └── tests/              # Frontend unit, contract, RBAC, and smoke tests
├── scripts/                # Admin creation, RBAC user seeding, and demo queue utilities
├── tests/                  # Pytest unit, API, PostgreSQL, HAPI FHIR, and live LLM tests
├── compose.yaml            # PostgreSQL 16.4 and HAPI FHIR Docker Compose services
├── requirements.txt        # Python dependencies
└── .env.example            # Sanitized environment configuration template
```

---

## 8. Installation Requirements
- **Python:** `3.10+` (tested with Python `3.11` / `3.14` venv)
- **Node.js:** `20+` and `npm`
- **Docker Desktop:** with Docker Compose v2.20+ (for PostgreSQL and HAPI FHIR)

Install Python and Node dependencies from the repository root:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
npm --prefix frontend install
```

---

## 9. Environment Configuration
1. Copy `.env.example` to `.env` at the repository root and configure:
   - `DATABASE_URL` (PostgreSQL connection string)
   - `JWT_SECRET_KEY` (at least 32 characters)
   - `OPENROUTER_API_KEY` (required for live LangGraph LLM reasoning)
   - `HAPI_FHIR_BASE_URL` (default `http://localhost:8080/fhir`)
2. Copy `frontend/.env.example` to `frontend/.env.local` and set:
   ```env
   NEXT_PUBLIC_API_BASE_URL=http://127.0.0.1:8000
   ```
   *(When `NEXT_PUBLIC_API_BASE_URL` is unset, the frontend runs in synthetic mock mode.)*

---

## 10. Database Setup
Start PostgreSQL and apply all Alembic migrations:
```powershell
docker compose up -d --wait postgres
.\.venv\Scripts\python.exe -m alembic upgrade head
```
Create an initial Administrator account (prompts securely for email and password):
```powershell
.\.venv\Scripts\python.exe scripts/create_admin.py
```

---

## 11. HAPI FHIR Setup
Start the local HAPI FHIR R4 container via Docker Compose:
```powershell
docker compose up -d --wait hapi
```
Verify HAPI FHIR is ready:
```powershell
Invoke-RestMethod "http://localhost:8080/fhir/metadata" -TimeoutSec 5 | Out-Null
```

---

## 12. Backend Execution
From the repository root (with `.venv` activated or explicit venv path):
```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir backend --host 127.0.0.1 --port 8000 --reload
```
FastAPI interactive Swagger docs are available at `http://127.0.0.1:8000/docs`.

---

## 13. Frontend Execution
```powershell
npm --prefix frontend run dev
```
Open `http://localhost:3000` in your browser.

---

## 14. AI Workflow Explanation
Concord's LangGraph pipeline (`ai/agent/graph.py`) executes 5 nodes over `PatientMatchingState`:
1. **`identity_resolution_node`**: Normalizes 9 demographic fields (`first_name`, `last_name`, `middle_name`, `date_of_birth`, `gender`, `phone`, `email`, `address`, `postal_code`) and produces field-level match/conflict/unknown comparisons.
2. **`evidence_node`**: Converts comparisons into structured evidence statements.
3. **`ai_agent_node`**: Calls `NemotronLLM` (`nvidia/nemotron-3-ultra-550b-a55b:free` via OpenRouter) to generate `Decision`, `Confidence`, and `Reason` (safely falling back to `REVIEW` if unavailable or malformed).
4. **`decision_node`**: Applies deterministic clinical safety guardrails — `MATCH` requires exact `first_name`, `last_name`, `date_of_birth`, `phone` or `email`, and **zero** conflicting fields; `NO_MATCH` requires conflicting names and DOB; all other cases route to `REVIEW`.
5. **`human_review_node`**: Marks `REVIEW` cases as `PENDING` for human decision in `/review`.

---

## 15. Testing Instructions
### Frontend Checks
```powershell
npm --prefix frontend run typecheck
node --test frontend/tests/*.test.js
npm --prefix frontend run build
```

### Backend & Integration Checks
```powershell
# Core unit & API suite (SQLite in-memory)
.\.venv\Scripts\python.exe -m pytest tests/ --ignore=tests/test_audit_pg.py --ignore=tests/test_reviews_pg_concurrency.py -m "not pg_integration and not integration and not live_llm" -q

# Isolated security/auth/masking suite
.\.venv\Scripts\python.exe -m pytest backend/tests/ -q

# PostgreSQL + HAPI FHIR integration (requires .env, PostgreSQL, and HAPI)
$env:HAPI_REQUIRED="1"; .\.venv\Scripts\python.exe -m pytest tests/ -m "pg_integration or integration" -q
.\.venv\Scripts\python.exe -m pytest tests/test_audit_pg.py tests/test_reviews_pg_concurrency.py -q
```

---

## 16. Synthetic Demo Instructions (Human Review Queue)
To populate isolated `DEMO_REV_` pairs through the real ingestion and LangGraph pipeline without altering existing records or `audit_events`:
```powershell
.\.venv\Scripts\python.exe scripts/demo_review_queue.py status
.\.venv\Scripts\python.exe scripts/demo_review_queue.py seed
```
To safely remove only `DEMO_REV_` demo records while preserving pre-existing data and `audit_events`:
```powershell
.\.venv\Scripts\python.exe scripts/demo_review_queue.py reset
```

---

## 17. Security and Privacy Considerations
- **4-Role RBAC:** `Administrator`, `Clinical Reviewer`, `Interoperability Operator`, and `Auditor` enforced on FastAPI endpoints (`require_roles`).
- **Credentials & Sessions:** Argon2id password hashing; HS256 JWTs embedding `sub` and `token_version` (`tv`), stored in `sessionStorage` with `401` auto-clear.
- **PII Masking & Reveal:** Demographics masked by default; temporary reveals require justification and are logged.
- **Audit Trail:** PostgreSQL `audit_events` with SHA-256 hash chaining, transaction-scoped PostgreSQL advisory locks (`pg_advisory_xact_lock`), and secret redaction.

---

## 18. Current Limitations
- Hospital-level multi-tenant data isolation is not implemented.
- Application-level API rate limiting is not implemented.
- Database-level audit immutability triggers are not enforced (tampering is detected via hash-chain verification).
- Standalone `ai/llm/ling.py` and `ai/llm/qwen.py` adapters reference retired `:free` OpenRouter slugs (not used by the active `NemotronLLM` workflow).
- Security Center multi-session listing/revocation is mock-mode only; live mode uses stateless JWTs with `token_version`.
- Concord is an academic/development platform and is not production-certified.

---

## 19. Future Scope
- Multi-tenant hospital data isolation and row-level security.
- Database triggers/permissions enforcing strict `INSERT`-only `audit_events`.
- Standalone FHIR validation preview endpoint and automated terminology suggestion agents.
- Application-level rate limiting and full Playwright/Chrome E2E browser CI suite.

---

## 20. Academic Project Attribution
Developed as an **M.Sc. Health Informatics & Analytics** / Healthcare AI Engineering project (**CONCORD** — `bhavithapriya/concord`).
