# CONCORD – REPOSITORY AUDIT & CLEANUP REPORT

**Repository:** `bhavithapriya/concord`  
**Audited Branch:** `develop` (HEAD: `36f42d7`)  
**Target Production Branch:** `main` (untouched)  
**Policy:** Audit-only report. No existing project files have been deleted, moved, or modified yet.

---

## 1. Executive Summary & Critical Findings

1. **CRITICAL `.gitignore` Tracking Bug (`frontend/lib/*`):**
   - Root `.gitignore` lines 18–21 currently contain:
     ```gitignore
     !frontend/lib/
     frontend/lib/*
     !frontend/lib/ingest.ts
     !frontend/lib/work.tsx
     ```
   - Because of `frontend/lib/*`, **7 active frontend source files are untracked and ignored by Git** (`rbac.ts`, `nav.ts`, `mask.ts`, `download.ts`, `mock.ts`, `mock2.ts`, `similarity.ts`), while only 5 files (`api.ts`, `ingest.ts`, `store.tsx`, `types.ts`, `work.tsx`) are tracked in `develop`.
   - **Impact:** A fresh `git clone` of `develop` or `main` will fail `tsc --noEmit` and `next build` because `AppLayout`, `Sidebar`, `Patients`, `Review`, and `Analytics` import those untracked files.
2. **Tracked Build Artifact (`frontend/tsconfig.tsbuildinfo`):**
   - `frontend/tsconfig.tsbuildinfo` (91,888 bytes) is currently tracked in Git and should be untracked (`git rm --cached`) and ignored via `*.tsbuildinfo`.
3. **5 Empty (0-byte) AI Stub Files:**
   - `ai/nodes/ingestion_node.py`, `ai/nodes/normalization_node.py`, `ai/tools/fhir_tools.py`, `ai/tools/patient_tools.py`, and `ai/tools/terminology_tools.py` are `0` bytes with **zero** imports anywhere in `backend/`, `ai/`, `tests/`, or `scripts/`.
4. **Root Clutter & Duplicate Documentation:**
   - Root contains 7 internal milestone/checklist/status markdown files (`CHECKLIST_JHANSI.md` duplicating `docs/checklist_jhansi.md`, `FINAL_PRESENTATION_OUTLINE.md`, `MILESTONE_5_*.md`, `MILESTONE_6_*.md`, `MILESTONE_7_*.md`, `MILESTONE_8_*.md`, `PROJECT_COMPLETION_STATUS.md`) alongside `reports/`.
5. **Security & Secrets Hygiene:**
   - **PASS:** `.env` and `frontend/.env.local` are **not** tracked in Git. No hardcoded API keys or JWT secrets were found in `backend/app/` or `scripts/`.
   - **Gap:** There is no root `.env.example` template for external developers (only `frontend/.env.example` exists).

---

## 2. Complete Repository Inventory (Categories A–J)

### A. Essential Production Source Code (RETAIN)
- **`frontend/app/`**: All App Router pages (`page.tsx`, `layout.tsx`, `globals.css`, `login/page.tsx`, `(app)/layout.tsx`, and `(app)/{about,analytics,audit,documentation,fhir/exchange,fhir/transformation,fhir/validation,hospitals,ingestion,overview,patients,resolution,review,security,settings,terminology}/page.tsx`).
- **`frontend/components/`**: Layout (`AppShell.tsx`, `Sidebar.tsx`, `Topbar.tsx`, `PageHeader.tsx`, `MaskBar.tsx`), UI primitives (`StatCard.tsx`, `StatusBadge.tsx`, `Status.tsx`, `DataTable.tsx`, `ConfidenceMeter.tsx`, `HospitalCard.tsx`, `Modal.tsx`, `Toast.tsx`, `EmptyState.tsx`, `LoadingSkeleton.tsx`, `Skeleton.tsx`, `Placeholder.tsx`), and feature components (`healthcare/Charts.tsx`, `healthcare/Case.tsx`, `security/Dialogs.tsx`, `settings/UserManagementSection.tsx`).
- **`frontend/lib/`**: All 12 modules (`api.ts`, `download.ts`, `ingest.ts`, `mask.ts`, `mock.ts`, `mock2.ts`, `nav.ts`, `rbac.ts`, `similarity.ts`, `store.tsx`, `types.ts`, `work.tsx`) — **must all be tracked in Git** (mock modules are needed for fallback/tests).
- **`backend/app/`**:
  - `main.py`, `core/` (`audit.py`, `base.py`, `database.py`, `masking.py`, `password.py`, `reveal.py`, `security.py`)
  - `api/v1/` (13 routers: `audit.py`, `auth.py`, `dashboard.py`, `fhir.py`, `health.py`, `hospitals.py`, `ingestion.py`, `matching.py`, `patients.py`, `reviews.py`, `settings.py`, `terminology.py`, `users.py`)
  - `models/` (10 model modules: `audit.py`, `clinical.py`, `feedback_record.py`, `hospital.py`, `match_result.py`, `patient.py`, `patient_source.py`, `review_record.py`, `terminology.py`, `user.py`)
  - `schemas/` (9 schema modules)
  - `services/` (12 service modules — note: `data_ingestion.py` and `patient_ingestion.py` are actively imported by `tests/`, so retain both)
- **`backend/alembic/`**: `env.py`, `script.py.mako`, and all migration revisions in `versions/` (must never be removed).
- **`ai/`**: `agent/graph.py`, `agent/state.py`, `nodes/{identity_resolution_node,evidence_node,ai_agent_node,decision_node,human_review_node}.py`, `llm/{model,inference,prompts,nemotron}.py`, `evaluation/{edge_cases,evaluate,metrics,run_edge_cases}.py`.
- **`fhir/`**: `hapi_client.py`, `validator.py`, `patient_transformer.py`, `encounter_transformer.py`, `condition_transformer.py`, `medication_transformer.py`, `observation_transformer.py`, `procedure_transformer.py`, `allergy_transformer.py`.
- **`scripts/`**: `create_admin.py`, `seed_rbac_users.py`, `demo_review_queue.py`.

### B. Essential Configuration (RETAIN / ADD)
- Root: `pyproject.toml`, `requirements.txt`, `pytest.ini`, `alembic.ini`, `compose.yaml`, `.gitignore` (fix required).
- Frontend: `frontend/package.json`, `frontend/package-lock.json`, `frontend/tsconfig.json`, `frontend/next.config.mjs`, `frontend/tailwind.config.ts`, `frontend/postcss.config.mjs`, `frontend/next-env.d.ts`, `frontend/.env.example`, `frontend/.gitignore`.
- **Recommended Addition:** Root `.env.example` (sanitized template with `DATABASE_URL`, `JWT_SECRET_KEY`, `OPENROUTER_API_KEY`, `HAPI_FHIR_BASE_URL`, `ACCESS_TOKEN_EXPIRE_MINUTES`).

### C. Essential Tests & Fixtures (RETAIN)
- **`tests/`**: `conftest.py` and all 56 Python test modules covering auth, RBAC, ingestion, matching, review concurrency, FHIR R4, HAPI integration, and PostgreSQL audit persistence.
- **`backend/tests/`**: `conftest.py` and 7 isolated SQLite security/auth/masking/reveal test modules.
- **`frontend/tests/`**: 9 `node --test` unit/contract test files (`*.test.js`) and `smoke/{admin,journey,pages}.js`.

### D. Public Project Documentation (RETAIN / UPDATE)
- `README.md` (update to comprehensive public academic/portfolio README per Task 6)
- `CONCORD_COMPLETE_USER_AND_TECHNICAL_GUIDE.md` (complete 12-part user & technical manual)
- `data/README.md` (synthetic data & terminology documentation)
- `docs/SYSTEM_ARCHITECTURE.md`, `docs/data-ingestion.md`, `docs/fhir-validation-and-hapi.md`, `docs/terminology-mappings.md`

### E. Synthetic Datasets & Reference Data (RETAIN)
- `data/synthetic/hospital_a.csv` (373 KB), `hospital_b.json` (1.51 MB), `master_patients.csv` (73 KB), `concord_edge_cases_hospital_a.csv`, `concord_edge_cases_hospital_b.json`, `demo_review_hospital_a.csv`, `demo_review_hospital_b.json`
- `data/processed/normalized_records.csv` (457 KB)
- `data/ground_truth/ground_truth.csv` (20 KB)
- `data/scripts/` (`build_terminology.py`, `check_terminology.py`, `generate_dataset.py`, `normalize.py`, `terminology_catalog.py`, `validate_dataset.py`)
- `data/terminology/` (`icd10/`, `loinc/`, `rxnorm/`, `snomed/`, `ucum/`)

### F. Internal Development Reports (MOVE / ARCHIVE)
Zero code, script, or test references exist for these internal milestone files:
- Root: `FINAL_PRESENTATION_OUTLINE.md`, `MILESTONE_5_HAPI_FHIR_VERIFICATION_REPORT.md`, `MILESTONE_6_SECURITY_PERFORMANCE_AUDIT.md`, `MILESTONE_7_FINAL_ACCEPTANCE_REPORT.md`, `MILESTONE_8_DOCUMENTATION_REPORT.md`, `PROJECT_COMPLETION_STATUS.md`
- `docs/evidence/` & `reports/` (`final_acceptance/`, `frontend/`, `phase_b/`)
- **Recommendation:** Move root milestone/status/outline files into `reports/milestones/` (or `docs/archive/`) so the repository root stays clean while preserving history.

### G. Generated Build Artifacts & Caches (UNTRACK / IGNORE)
- `frontend/tsconfig.tsbuildinfo` (91,888 bytes) — **currently tracked in Git**; untrack with `git rm --cached` and ignore `*.tsbuildinfo`.
- `.venv/`, `.pytest_cache/`, `__pycache__/`, `concord.egg-info/`, `frontend/node_modules/`, `frontend/.next/`, `fhir/hapi-fhir-server/target/` — keep excluded from Git via `.gitignore`.

### H. Duplicate or Obsolete Files (CANDIDATE REMOVAL / ARCHIVE)
- `CHECKLIST_JHANSI.md` (21,209 bytes at root) vs `docs/checklist_jhansi.md` (15,311 bytes) — duplicate internal task checklist; zero code/test references. Recommend archiving or removing root `CHECKLIST_JHANSI.md` (and moving `docs/checklist_jhansi.md` to `reports/` if retained).
- `ai/llm/ling.py` & `ai/llm/qwen.py` — legacy OpenRouter adapters using retired `:free` slugs (`inclusionai/ling-3.0-flash-sante:free`, `qwen/qwen3.8-27b:free`). **Retain** for now (referenced by `tests/test_ling.py` and `tests/test_qwen_adapter.py`) and document clearly in README/limitations.

### I. Unused or Empty Modules (CANDIDATE REMOVAL)
Verified `0` bytes and `0` references in `backend/`, `ai/`, `tests/`, `scripts/`:
1. `ai/nodes/ingestion_node.py` (0 bytes)
2. `ai/nodes/normalization_node.py` (0 bytes)
3. `ai/tools/fhir_tools.py` (0 bytes)
4. `ai/tools/patient_tools.py` (0 bytes)
5. `ai/tools/terminology_tools.py` (0 bytes)

### J. Sensitive or Potentially Unsafe Files (DO NOT COMMIT)
- `.env` (root, 232 bytes) — **untracked**, contains `DATABASE_URL`, `JWT_SECRET_KEY`, `OPENROUTER_API_KEY`.
- `frontend/.env.local` (48 bytes) — **untracked**, contains `NEXT_PUBLIC_API_BASE_URL`.
- **Action:** Keep both ignored via `.gitignore`; never commit.

---

## 3. Observed Test & Build Status

| Check | Status | Details |
| :--- | :--- | :--- |
| Frontend TypeScript (`npm --prefix frontend run typecheck`) | **PASS** | `tsc --noEmit` exit `0`. |
| Frontend Unit/Contract Tests (`node --test frontend/tests/*.test.js`) | **PASS (38/38)** | All 38 assertions pass. |
| Frontend Production Build (`npm --prefix frontend run build`) | **PASS** | All 21/21 static routes compiled. |
| Core Backend Suite (`tests/` excl. PG/integration/live_llm) | **PASS (175/175)** | Auth, RBAC, ingestion, matching, reviews, terminology, FHIR, audit. |
| Isolated SQLite Suite (`backend/tests/`) | **PASS (63/63)** | Security, reveal, masking, auth, audit RBAC. |
| PostgreSQL Audit & Review Concurrency | **PASS (8/8)** | `test_audit_pg.py` + `test_reviews_pg_concurrency.py` with `.env`. |
| PostgreSQL + HAPI Integration (`HAPI_REQUIRED=1`) | **PASS (13/13)** | Live PostgreSQL + HAPI FHIR R4 (`localhost:8080/fhir`). |
| Live OpenRouter / LangGraph (`LIVE_LLM_REQUIRED=1`) | **PARTIAL PASS (4/6)** | `test_nemotron_graph.py`, `test_match_case.py`, `test_ai_verification.py`, `test_openrouter.py` PASS; `test_ling.py` & `test_qwen_adapter.py` fail `404` on retired `:free` slugs. |
| Interactive Chrome Browser UI QA | **NOT TESTED** | `DevToolsActivePort` unavailable in this environment. |

---

## 4. Recommended Cleanup & Hygiene Actions (Awaiting Approval)

1. **Fix `.gitignore`:**
   - Remove `frontend/lib/*` exclusion so all 12 files in `frontend/lib/` are tracked cleanly.
   - Add ignores for `*.tsbuildinfo`, `frontend/.env*.local`, `fhir/hapi-fhir-server/target/`, and IDE files (`.vscode/`, `.idea/`).
2. **Untrack generated artifact:** `git rm --cached frontend/tsconfig.tsbuildinfo`.
3. **Remove 5 confirmed 0-byte empty stubs:** `ai/nodes/{ingestion_node,normalization_node}.py` and `ai/tools/{fhir_tools,patient_tools,terminology_tools}.py`.
4. **Tidy root milestone clutter:** Move root `MILESTONE_*.md`, `FINAL_PRESENTATION_OUTLINE.md`, `PROJECT_COMPLETION_STATUS.md`, and `CHECKLIST_JHANSI.md` into `reports/milestones/` (removing duplicate `CHECKLIST_JHANSI.md` if superseded by `docs/checklist_jhansi.md`).
5. **Add root `.env.example`** (sanitized placeholders only) and **update `README.md`** with all 20 required sections.

---

**STOPPING HERE FOR APPROVAL:** No existing project files have been deleted, moved, or modified. Please confirm if I should apply these cleanup, `.gitignore`, `.env.example`, and `README.md` updates on `develop`.
