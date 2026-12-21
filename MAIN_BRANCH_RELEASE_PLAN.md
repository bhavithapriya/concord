# CONCORD – `main` BRANCH RELEASE PLAN

**Repository:** `bhavithapriya/concord`  
**Source Branch:** `develop` (`f0a28c3`) — kept intact as the full development workspace  
**Target Branch:** `main` (currently `aba6af2`) — **not modified yet; awaiting approval**

> **Release Objective:** Produce a clean, professional, reproducible `main` branch containing everything needed to install, configure, migrate, run, test, and demonstrate Concord, while excluding internal milestone reports, audit/evidence logs, empty placeholder stubs, and local HAPI submodule build clutter — **without deleting anything from `develop`**.

---

## 1. Classification of Complete `develop` Tree (Categories A–J)

### A. Essential Application Files (RETAIN in `main`)
- **`frontend/app/`**: All Next.js 14 App Router pages (`page.tsx`, `layout.tsx`, `globals.css`, `login/page.tsx`, `(app)/layout.tsx`, and all 16 protected routes: `about`, `analytics`, `audit`, `documentation`, `fhir/{exchange,transformation,validation}`, `hospitals`, `ingestion`, `overview`, `patients`, `resolution`, `review`, `security`, `settings`, `terminology`).
- **`frontend/components/`**: All layout (`AppShell.tsx`, `Sidebar.tsx`, `Topbar.tsx`, `PageHeader.tsx`, `MaskBar.tsx`), UI primitives (`StatCard.tsx`, `StatusBadge.tsx`, `Status.tsx`, `DataTable.tsx`, `ConfidenceMeter.tsx`, `HospitalCard.tsx`, `Modal.tsx`, `Toast.tsx`, `EmptyState.tsx`, `LoadingSkeleton.tsx`, `Skeleton.tsx`, `Placeholder.tsx`), and feature components (`healthcare/{Charts,Case}.tsx`, `security/Dialogs.tsx`, `settings/UserManagementSection.tsx`).
- **`frontend/lib/`**: All 12 modules (`api.ts`, `download.ts`, `ingest.ts`, `mask.ts`, `mock.ts`, `mock2.ts`, `nav.ts`, `rbac.ts`, `similarity.ts`, `store.tsx`, `types.ts`, `work.tsx`).
- **`backend/app/`**: `main.py`, `core/` (`audit.py`, `base.py`, `database.py`, `masking.py`, `password.py`, `reveal.py`, `security.py`), `api/v1/` (13 routers), `schemas/` (9 modules), `services/` (12 modules).

### B. Required Configuration & Dependencies (RETAIN in `main`)
- Root: `.gitignore`, `.env.example`, `pyproject.toml`, `requirements.txt`, `pytest.ini`, `alembic.ini`, `compose.yaml`
- Frontend: `frontend/package.json`, `frontend/package-lock.json`, `frontend/tsconfig.json`, `frontend/next.config.mjs`, `frontend/tailwind.config.ts`, `frontend/postcss.config.mjs`, `frontend/next-env.d.ts`, `frontend/.env.example`, `frontend/.gitignore`

### C. Database Models & Migrations (RETAIN in `main`)
- **`backend/app/models/`**: `audit.py`, `clinical.py`, `feedback_record.py`, `hospital.py`, `match_result.py`, `patient.py`, `patient_source.py`, `review_record.py`, `terminology.py`, `user.py`
- **`backend/alembic/`**: `env.py`, `script.py.mako`, `README`, and all 13 migration files under `backend/alembic/versions/`

### D. AI Workflow & Integrations (RETAIN in `main`, except unused stubs in J)
- **`ai/agent/`**: `graph.py`, `state.py`
- **`ai/nodes/`**: `identity_resolution_node.py`, `evidence_node.py`, `ai_agent_node.py`, `decision_node.py`, `human_review_node.py`
- **`ai/llm/`**: `model.py`, `inference.py`, `prompts.py`, `nemotron.py` *(active)*, plus `ling.py` & `qwen.py` *(retain if keeping `test_ling.py` & `test_qwen_adapter.py`, or exclude together — see Section 4 & 5)*
- **`ai/evaluation/`**: `edge_cases.py`, `evaluate.py`, `metrics.py`, `run_edge_cases.py`
- **`fhir/`**: `__init__.py`, `hapi_client.py`, `validator.py`, and all 7 transformers (`patient`, `encounter`, `condition`, `medication`, `observation`, `procedure`, `allergy`)

### E. Essential Tests (RETAIN in `main`)
- **`tests/`**: `conftest.py` and all 56 Python test modules
- **`backend/tests/`**: `conftest.py` and 7 isolated SQLite security/auth/masking/reveal test modules
- **`frontend/tests/`**: 9 `node --test` unit/contract suites (`*.test.js`) and `smoke/{admin,journey,pages}.js`

### F. Documentation Required by Users (RETAIN in `main`)
- `README.md`
- `CONCORD_COMPLETE_USER_AND_TECHNICAL_GUIDE.md`
- `frontend/README.md`
- `data/README.md`
- `docs/SYSTEM_ARCHITECTURE.md`, `docs/data-ingestion.md`, `docs/fhir-validation-and-hapi.md`, `docs/terminology-mappings.md`

### G. Synthetic Demo Datasets & Scripts (RETAIN in `main`)
- `data/synthetic/` (`hospital_a.csv`, `hospital_b.json`, `master_patients.csv`, `concord_edge_cases_hospital_a.csv`, `concord_edge_cases_hospital_b.json`, `demo_review_hospital_a.csv`, `demo_review_hospital_b.json`)
- `data/processed/normalized_records.csv`
- `data/ground_truth/ground_truth.csv`
- `data/terminology/` (`icd10/`, `loinc/`, `rxnorm/`, `snomed/`, `ucum/`)
- `data/scripts/` (`build_terminology.py`, `check_terminology.py`, `generate_dataset.py`, `normalize.py`, `terminology_catalog.py`, `validate_dataset.py`)
- `scripts/` (`create_admin.py`, `seed_rbac_users.py`, `demo_review_queue.py`)

### H. Internal Reports & Development Notes (EXCLUDE from `main`, KEEP in `develop`)
- Root internal files:
  - `CHECKLIST_JHANSI.md`
  - `FINAL_PRESENTATION_OUTLINE.md`
  - `MILESTONE_5_HAPI_FHIR_VERIFICATION_REPORT.md`
  - `MILESTONE_6_SECURITY_PERFORMANCE_AUDIT.md`
  - `MILESTONE_7_FINAL_ACCEPTANCE_REPORT.md`
  - `MILESTONE_8_DOCUMENTATION_REPORT.md`
  - `PROJECT_COMPLETION_STATUS.md`
  - `REPOSITORY_AUDIT_REPORT.md`
- `docs/checklist_jhansi.md`
- `docs/evidence/` (`CONCORD_Live_HAPI_Integration_Test_2026-11-25.txt`, `CONCORD_Live_Nemotron_PostgreSQL_E2E_Test_2026-11-25.txt`, `milestone2_evaluation_report.{json,md}`)
- `reports/` (all 13 files under `reports/final_acceptance/`, `reports/frontend/`, `reports/phase_b/`)

### I. Generated Files & Unnecessary Artifacts (ALREADY EXCLUDED / EXCLUDE from `main`)
- `frontend/tsconfig.tsbuildinfo` (already untracked in `f0a28c3`)
- `.env`, `frontend/.env.local`, `.venv/`, `frontend/node_modules/`, `frontend/.next/`, `__pycache__/`, `.pytest_cache/`, `concord.egg-info/` (already ignored)
- `fhir/hapi-fhir-server` (gitlink/submodule checkout — Docker Compose `hapiproject/hapi:v8.12.0-2` is the official HAPI FHIR runtime)

### J. Experimental or Unused Files (EXCLUDE from `main`, KEEP in `develop`)
- 5 confirmed 0-byte empty stub files:
  - `ai/nodes/ingestion_node.py`
  - `ai/nodes/normalization_node.py`
  - `ai/tools/fhir_tools.py`
  - `ai/tools/patient_tools.py`
  - `ai/tools/terminology_tools.py`

---

## 2. Proposed Directory Structure for `main`

```
concord/
├── .env.example
├── .gitignore
├── CONCORD_COMPLETE_USER_AND_TECHNICAL_GUIDE.md
├── README.md
├── alembic.ini
├── compose.yaml
├── pyproject.toml
├── pytest.ini
├── requirements.txt
├── ai/
│   ├── agent/          # graph.py, state.py
│   ├── evaluation/     # edge_cases.py, evaluate.py, metrics.py, run_edge_cases.py
│   ├── llm/            # model.py, inference.py, prompts.py, nemotron.py, ling.py, qwen.py
│   └── nodes/          # 5 active LangGraph nodes
├── backend/
│   ├── alembic/        # env.py, script.py.mako, versions/ (13 migrations)
│   ├── app/            # api/v1/, core/, models/, schemas/, services/, main.py
│   └── tests/          # 7 isolated SQLite security/auth/masking tests + conftest.py
├── data/
│   ├── README.md
│   ├── ground_truth/   # ground_truth.csv
│   ├── processed/      # normalized_records.csv
│   ├── scripts/        # 6 dataset/terminology generation & validation scripts
│   ├── synthetic/      # 7 synthetic CSV/JSON datasets (including DEMO_REV_*)
│   └── terminology/    # icd10, loinc, rxnorm, snomed, ucum
├── docs/
│   ├── SYSTEM_ARCHITECTURE.md
│   ├── data-ingestion.md
│   ├── fhir-validation-and-hapi.md
│   └── terminology-mappings.md
├── fhir/               # hapi_client.py, validator.py, 7 resource transformers
├── frontend/           # Next.js 14 app, components, lib (12 modules), tests (12 files), configs
├── scripts/            # create_admin.py, seed_rbac_users.py, demo_review_queue.py
└── tests/              # 56 pytest unit, API, PG, HAPI, and LLM tests + conftest.py
```

---

## 3. Summary of Files to Retain vs. Exclude in `main`

- **Retained:** All files in Categories **A, B, C, D, E, F, G** (complete working Next.js + FastAPI + PostgreSQL + Alembic + LangGraph + FHIR R4 application, all 75 Python/JS test suites, all synthetic/terminology/ground-truth datasets, all user/technical docs, and setup/demo scripts).
- **Excluded from `main` (preserved in `develop`):**
  1. `CHECKLIST_JHANSI.md`, `docs/checklist_jhansi.md`
  2. `FINAL_PRESENTATION_OUTLINE.md`, `PROJECT_COMPLETION_STATUS.md`, `REPOSITORY_AUDIT_REPORT.md`
  3. `MILESTONE_5_HAPI_FHIR_VERIFICATION_REPORT.md`, `MILESTONE_6_SECURITY_PERFORMANCE_AUDIT.md`, `MILESTONE_7_FINAL_ACCEPTANCE_REPORT.md`, `MILESTONE_8_DOCUMENTATION_REPORT.md`
  4. `docs/evidence/*` (4 files)
  5. `reports/**` (13 files)
  6. `fhir/hapi-fhir-server` (gitlink)
  7. `ai/nodes/ingestion_node.py`, `ai/nodes/normalization_node.py`, `ai/tools/fhir_tools.py`, `ai/tools/patient_tools.py`, `ai/tools/terminology_tools.py` (5 empty 0-byte stubs)

---

## 4. Dependency & Import Verification Report

- Verified via repository-wide `Select-String` across `backend/**/*.py`, `ai/**/*.py`, `fhir/*.py`, `tests/*.py`, `scripts/*.py`, `data/scripts/*.py`, and `frontend/**/*.{ts,tsx,js}`:
  - **Zero references** to any file in `reports/`, `docs/evidence/`, `docs/checklist_jhansi.md`, `CHECKLIST_JHANSI.md`, `MILESTONE_*`, `FINAL_PRESENTATION_OUTLINE.md`, `PROJECT_COMPLETION_STATUS.md`, `REPOSITORY_AUDIT_REPORT.md`, `fhir/hapi-fhir-server`, or the 5 empty 0-byte `ai/` files.
  - **Active references confirmed (must retain):**
    - `backend/app/services/data_ingestion.py` & `patient_ingestion.py` → imported by 5 test files in `tests/`.
    - `frontend/lib/mock.ts` & `mock2.ts` → imported by `frontend/lib/api.ts`, `store.tsx`, `analytics`, `fhir/*`, `overview`, `settings`.
    - `ai/llm/ling.py` & `qwen.py` → imported by `tests/test_ling.py` and `tests/test_qwen_adapter.py` (retained in `main` so `pytest` collection/execution never hits `ImportError`).

---

## 5. Potential Risks & Mitigations

| Risk | Likelihood | Mitigation |
| :--- | :--- | :--- |
| Excluding `ling.py`/`qwen.py` breaks `pytest` test collection (`test_ling.py`, `test_qwen_adapter.py`) | High if excluded | **Retain** `ling.py` and `qwen.py` in `main` (and document their retired `:free` slugs in `README.md` Section 18). |
| Local Maven/Java HAPI users looking for `fhir/hapi-fhir-server` | Low | `compose.yaml` (`hapiproject/hapi:v8.12.0-2`) is the documented runtime in `README.md`; `fhir/hapi-fhir-server` remains available in `develop`. |
| Accidentally losing internal reports during cleanup | None if done on release branch | Create a temporary release branch from `develop` (or sync `main` cleanly) without deleting anything from `develop`. |
| Re-running `pytest` / `tsc` / `next build` after preparing `main` | Required | After preparing the release branch, run `tsc --noEmit`, `node --test frontend/tests/*.test.js`, `next build`, `pytest backend/tests/`, and `pytest tests/` before merging into `main`. |

---

**STOPPING HERE FOR APPROVAL:** No branches were created or switched, and no project files were modified or deleted. Please confirm if you approve this plan so we can prepare the `main` release cleanly while keeping `develop` intact.
