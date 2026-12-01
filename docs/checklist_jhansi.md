# CONCORD
## Individual Work Checklist — Jhansi
### Data Engineering & FHIR
**Primary ownership:** Hospital A/B data formats, synthetic data support, ingestion/normalization, common patient schema, terminology mapping, FHIR transformation and validation.
**Project:** Privacy-preserving patient identity resolution and FHIR-based cross-hospital interoperability.

**Status key:**
- ☐ Not started
- 🟡 Implemented, testing pending
- ✅ Completed and tested
- ⚠️ Blocked

---

### A. Hospital data and source formats

| Status | Task | Evidence / Notes |
| :---: | :--- | :--- |
| ✅ | Verify Hospital A CSV structure, required fields and sample records. | `data/synthetic/hospital_a.csv` contains 480 patients across 916 encounter rows. Verified required MVP fields (`Patient_ID`, `First_Name`, `Last_Name`, `DOB`, `Gender`, `Diagnosis`, `Diagnosis_Code`, `Medication`, `Lab_Test`) via `data/scripts/validate_dataset.py` (PASS) and `tests/test_data_ingestion.py::test_hospital_a_ingestion_and_encounter_grouping` (PASS). |
| ✅ | Verify Hospital B JSON structure, required fields and sample records. | `data/synthetic/hospital_b.json` contains 480 patients with nested structures (`MRN`, `patient`, `encounters`, `conditions`, `medications`, `observations`). Verified via `data/scripts/validate_dataset.py` (PASS) and `tests/test_data_ingestion.py::test_hospital_b_ingestion` (PASS). |
| ✅ | Verify local patient identifiers and hospital/source identifiers are preserved. | `backend/app/services/ingestion.py` records `(source_system, source_patient_id)` in `PatientSource` table; verified in `tests/test_patient_mapper.py::test_maps_patient_identity_and_demographics` (PASS), `tests/test_data_integration_edge_cases.py::test_fhir_ids_fall_back_to_source_patient_id` (PASS), and `tests/test_patient_ingestion_workflow.py` (PASS). |
| ✅ | Verify synthetic datasets contain intended overlapping and non-overlapping patients. | `data/scripts/validate_dataset.py` executed: all 15 automated checks PASSED (600 master, 480 Hospital A, 480 Hospital B, 360 shared [300 MATCH, 60 REVIEW], 120 A-only, 120 B-only, 36 hard negatives, case distribution: Easy 120, Moderate 108, Difficult 72, Ambiguous 60). Documented in `data/README.md`. |
| ✅ | Document expected row counts and source-format constraints. | Fully documented in `data/README.md` (row counts and dataset breakdown) and `docs/data-ingestion.md` (5 MB upload limit, multipart requirements, XLSX rejection 415, encounter grouping rules). |

---

### B. Parsing, normalization and common schema

| Status | Task | Evidence / Notes |
| :---: | :--- | :--- |
| ✅ | Verify CSV parsing and JSON parsing. | Implemented in `backend/app/services/data_ingestion.py` (`normalize_hospital_a`, `normalize_hospital_b`) and `backend/app/services/ingestion.py`. Tested in `tests/test_data_ingestion.py` (`test_hospital_a_ingestion_and_encounter_grouping` and `test_hospital_b_ingestion`) — both PASSED. |
| ✅ | Normalize demographic fields into the agreed CommonPatient schema. | `backend/app/schemas/common_patient.py` defines `CommonPatient`. Demographic normalization (names, multi-format dates, gender standardization) implemented in `backend/app/services/data_ingestion.py`; tested in `tests/test_patient_mapper.py::test_maps_patient_identity_and_demographics` (PASS). |
| ✅ | Normalize supported clinical fields. | Normalization for Encounters, Conditions, Medications, Observations, VitalSigns, Procedures, and Allergies implemented in `backend/app/services/data_ingestion.py` and `backend/app/services/clinical_repository.py`. Tested in `tests/test_patient_mapper.py::test_maps_all_clinical_resources` (PASS) and `tests/test_clinical_persistence.py::test_persists_multiple_clinical_resources_and_vitals` (PASS). |
| ✅ | Handle missing, malformed and invalid values consistently. | Empty strings and missing fields sanitized to `None`; malformed values generate structured `IngestionIssue` warnings/errors. Tested in `tests/test_vital_sign_persistence.py::test_incomplete_vitals_are_safe_and_empty_rows_are_not_persisted` (PASS), `tests/test_clinical_persistence.py::test_skips_empty_and_rejects_clinical_records_missing_required_fields` (PASS), and `tests/test_data_integration_edge_cases.py::test_validation_errors_are_not_silently_discarded` (PASS). |
| ✅ | Validate CommonPatient/Pydantic schema output. | Pydantic validation enforced via `CommonPatient.model_validate()` in `backend/app/services/ingestion.py`. Tested in `tests/test_patient_mapper.py` (PASS) and `tests/test_data_ingestion.py` (PASS). |
| ✅ | Verify source-to-common-patient mappings and hospital provenance. | Verified `PatientSource` provenance tracking and prevention of illegal cross-merging of same-hospital identities in `tests/test_patient_ingestion_workflow.py::test_hospital_import_creates_linked_source_and_clinical_records` (PASS) and `test_same_hospital_sources_cannot_be_merged` (PASS). |
| ✅ | Document accepted/rejected/skipped record-count definitions. | Fully documented in `docs/data-ingestion.md` (lines 12–28) and reflected in `backend/app/schemas/ingestion.py` (`total_records_received`, `source_rows_received`, `processed_records`, `rejected_records`, `skipped_records`). |

---

### C. Terminology mapping

| Status | Task | Evidence / Notes |
| :---: | :--- | :--- |
| ✅ | Verify terminology reference data used by the project. | Reference tables in `data/terminology/{snomed,loinc,icd10,rxnorm,ucum}/`. Validated by `data/scripts/check_terminology.py` (55 condition concepts verified, 0 missing SNOMED CT codes) and `tests/test_build_terminology.py` (3/3 tests PASSED). Documented in `data/README.md`. |
| ✅ | Verify supported SNOMED CT or other terminology mappings where implemented. | Curated code pairs are in `data/scripts/terminology_catalog.py` and generated reference tables. FHIR transformers preserve supplied codes; they do not resolve descriptions or translate between code systems. See [terminology-mappings.md](terminology-mappings.md) for examples and tested pass-through behavior. |
| 🟡 | Handle unmapped or unsupported clinical codes. | Lab observation codes now receive the LOINC system URI only when present in the maintained LOINC reference table; unknown codes are preserved without a system URI. Verified in `tests/test_fhir_observation.py`. General crosswalk validation or translation for other clinical code systems is still needed; see [terminology-mappings.md](terminology-mappings.md). |
| ✅ | Preserve original codes and display values where appropriate. | Original source codes and descriptions preserved in `code.coding` and `code.text` across Condition, Observation, MedicationRequest, and Procedure transformers (`fhir/*_transformer.py`). |
| ✅ | Provide examples of successful and unsuccessful terminology mappings. | Concrete catalog matches and unmapped/local-code examples, with current runtime behavior and limitations, are documented in [terminology-mappings.md](terminology-mappings.md). |

---

### D. FHIR R4 transformation

| Status | Task | Evidence / Notes |
| :---: | :--- | :--- |
| ✅ | Transform CommonPatient into a FHIR R4 Patient resource. | Implemented in `fhir/patient_transformer.py` (`common_patient_to_fhir`). Tested in `tests/test_fhir_patient.py::test_common_patient_to_fhir` (PASS). |
| ✅ | Verify Encounter transformation where supported. | Implemented in `fhir/encounter_transformer.py` (`common_patient_to_fhir_encounters`). Tested in `tests/test_fhir_encounter.py::test_common_patient_to_fhir_encounters` (PASS). |
| ✅ | Verify Condition transformation where supported. | Implemented in `fhir/condition_transformer.py` (`common_patient_to_fhir_conditions`). Tested in `tests/test_fhir_condition.py::test_common_patient_to_fhir_conditions` (PASS). |
| ✅ | Verify Observation transformation where supported. | Implemented in `fhir/observation_transformer.py` (`common_patient_to_fhir_observations` for lab results and vital signs). Tested in `tests/test_fhir_observation.py::test_common_patient_to_fhir_observations` (PASS). |
| ✅ | Verify MedicationRequest transformation where supported. | Implemented in `fhir/medication_transformer.py` (`common_patient_to_fhir_medications`). Tested in `tests/test_fhir_medication.py::test_common_patient_to_fhir_medications` (PASS). |
| ✅ | Verify Procedure and AllergyIntolerance mappings only where implemented. | Implemented in `fhir/procedure_transformer.py` and `fhir/allergy_transformer.py`. Tested in `tests/test_data_integration_edge_cases.py::test_fhir_ids_fall_back_to_source_patient_id` (PASS) and `tests/test_clinical_persistence.py` (PASS). |
| ✅ | Maintain valid patient references and resource relationships. | Valid references (`subject: {"reference": "Patient/{id}"}`) generated in transformers and updated dynamically during ingestion/export in `backend/app/api/v1/fhir.py` (lines 117–132). Tested in `tests/test_fhir_validator.py` (PASS). |

---

### E. FHIR validation and HAPI handoff

| Status | Task | Evidence / Notes |
| :---: | :--- | :--- |
| ✅ | Validate generated FHIR resource JSON and required fields. | Implemented in `fhir/validator.py::validate_fhir_resource`. Tested in `tests/test_fhir_validator.py::test_validate_fhir_mvp_resources` (PASS) and `tests/test_fhir_json_output.py::test_fhir_json_output` (PASS). |
| ✅ | Verify resource compatibility with FHIR R4. | Complies with FHIR R4 schemas and value sets. Tested in `tests/test_fhir_validator.py` (PASS) and `tests/test_fhir_bundle_validator.py::test_validate_fhir_bundle` (PASS). |
| ✅ | Test validation failures for malformed resources. | Tested in `tests/test_fhir_validator.py::test_invalid_fhir_resource` (asserts missing required fields trigger validation failure with specific error message) (PASS). |
| ✅ | Provide sample transformed resources and validation evidence. | Serialized JSON covering all 5 core resource types validated in `tests/test_fhir_json_output.py` (PASS); full 5-resource FHIR Bundle validated in `tests/test_fhir_bundle_validator.py` (PASS). |
| 🟡 ⚠️ | Coordinate with Priya to submit resources to HAPI FHIR. | **BLOCKED / PENDING LIVE INTEGRATION:** Client code (`fhir/hapi_client.py`), conversion endpoint (`POST /api/v1/fhir/convert/{patient_id}`), and integration test suite (`tests/test_hapi_*.py`) are implemented. However, all 6 integration tests are SKIPPED because the live HAPI FHIR server (`http://localhost:8080/fhir`) is offline in this environment. Requires Priya (Backend / DevOps) to start the HAPI service container (`compose.yaml`). |
| 🟡 | Verify resource retrieval/read-back and document unsupported resource types. | Unsupported types and the structural-validation scope are documented in [fhir-validation-and-hapi.md](fhir-validation-and-hapi.md). Offline tests cover `get_patient` request handling and unsupported-resource rejection. The live create/read-back test was skipped because HAPI is unavailable at `localhost:8080` and Docker is not installed in this environment. |

---

### Completion and handoff

Before marking a task complete, attach evidence such as a passing test, API response, screenshot, sample output, commit or validated FHIR resource.
Record blockers and dependencies clearly, then hand off the verified output to the relevant team member for integration.


---

## Terminology Persistence & UI Integration — 2026-11-30

- **Implemented & Verified:**
  - Persistent models `TerminologyMapping` and `TerminologyMappingHistory` in `backend/app/models/terminology.py`, with Alembic migration `20261130_add_terminology_mappings`.
  - Terminology service (`backend/app/services/terminology_service.py`) supporting SNOMED CT, LOINC, ICD-10, RxNorm, and UCUM reference validation without fabricating codes.
  - RBAC-protected API router (`backend/app/api/v1/terminology.py`) mounted at `/api/v1/terminology/`.
  - Frontend integration in `frontend/app/(app)/terminology/page.tsx` and `frontend/lib/api.ts` replacing `useWork` demo state.
  - Test evidence: `pytest tests/test_terminology_api.py tests/test_rbac_roles.py tests/test_fhir_observation.py -v` (**15 passed**); `npm --prefix frontend run typecheck` (**PASS**).

## Analytics, Hospitals & Frontend QA — 2026-11-30

- **Analytics:** Added optional `start_date`/`end_date` filters to `GET /api/v1/dashboard/summary` and updated `frontend/app/(app)/analytics/page.tsx` to distinguish unavailable HAPI FHIR from zero records.
- **Hospitals:** Implemented `HospitalRegistry` (`backend/app/models/hospital.py`), Alembic migration `20261130_add_hospital_registry`, RBAC-protected `/api/v1/hospitals/` router (`backend/app/api/v1/hospitals.py`), and live UI (`frontend/app/(app)/hospitals/page.tsx`).
- **Verification:**
  - `pytest tests/test_analytics_and_hospitals.py tests/test_terminology_api.py tests/test_rbac_roles.py -v` (**16 passed**)
  - `npm --prefix frontend run typecheck` (**PASS**)

## Milestone 1 — AI–FastAPI Integration Audit — 2026-11-30

- **Offline Test Evidence:** `tests/test_matching_run.py`, `tests/test_human_review_graph.py`, `tests/test_reviews.py`, `tests/test_e2e_workflow_integration.py` (**33 passed**); `tests/test_ai_error_handling.py` (**8 passed**).
- **Live Blockers:** Live OpenRouter Nemotron LLM & live PostgreSQL (`localhost:5432` offline).

## Milestone 2 — AI Evaluation, Ground Truth & Performance Metrics — 2026-11-30

- **Implemented & Tested:** `calculate_clinical_evaluation_metrics` & `generate_evaluation_reports` (`ai/evaluation/metrics.py`); `pytest tests/test_evaluation_metrics.py -v` (**9 passed**).
- **Live LLM Evaluation:** Separate; not run in this offline environment.
- **Final 14-Case Dataset Evaluation (`BASELINE_DATASET_EXPECTATIONS`):** `docs/evidence/milestone2_evaluation_report.json` & `docs/evidence/milestone2_evaluation_report.md` (`total_cases=14`, `TRUE_MATCH=2`, `TRUE_NON_MATCH=2`, `AMBIGUOUS=10`, `automatic_decision_coverage=0.2857`).

## Milestone 3 — Backend Reliability, PostgreSQL Integrity & API Audit — 2026-11-30

- **Alembic Head:** `20261130_add_hospital_registry (head)`.
- **Offline Regression:** **63 passed** across matching, human review, RBAC, terminology, analytics, hospitals, FHIR, AI error handling, and evaluation metrics.
- **PostgreSQL (`localhost:5432`):** **BLOCKED** (offline; `tests/test_reviews_pg_concurrency.py` 5 failed with `ConnectionTimeout`).
- **Targeted Verification (2026-11-30):** Alembic ancestry verified (`20261126_unique_review_match_result` → `20261126_add_user_role` → `20261130_add_terminology_mappings` → `20261130_add_hospital_registry (head)`); `auto_apply_match` not exposed on `POST /api/v1/matching/run`; PostgreSQL (`localhost:5432`) remains **BLOCKED** in sandbox.

## Milestone 4 — Frontend Workflow Integration & Browser QA — 2026-11-30

- **Browser CDP QA:** Executed against `http://localhost:3000` via Chrome CDP (`127.0.0.1:9222`, Chrome 158.0.8127.88) across all 17 routes.
- **PostgreSQL:** `localhost:5432` reachable on host; `alembic` head `20261130_add_hospital_registry`; `tests/test_reviews_pg_concurrency.py` **5 passed**.
- **HAPI FHIR:** **BLOCKED** (`localhost:8080` offline).
