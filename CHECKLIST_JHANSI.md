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
| ✅ | Verify supported SNOMED CT or other terminology mappings where implemented. | Curated code pairs are in `data/scripts/terminology_catalog.py` and generated reference tables. FHIR transformers preserve supplied codes; they do not resolve descriptions or translate between code systems. See `docs/terminology-mappings.md` for examples and tested pass-through behavior. |
| 🟡 | Handle unmapped or unsupported clinical codes. | Lab observation codes now receive the LOINC system URI only when present in the maintained LOINC reference table; unknown codes are preserved without a system URI. Verified in `tests/test_fhir_observation.py`. General crosswalk validation or translation for other clinical code systems is still needed; see `docs/terminology-mappings.md`. |
| ✅ | Preserve original codes and display values where appropriate. | Original source codes and descriptions preserved in `code.coding` and `code.text` across Condition, Observation, MedicationRequest, and Procedure transformers (`fhir/*_transformer.py`). |
| ✅ | Provide examples of successful and unsuccessful terminology mappings. | Concrete catalog matches and unmapped/local-code examples, with current runtime behavior and limitations, are documented in `docs/terminology-mappings.md`. |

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
| 🟡 | Verify resource retrieval/read-back and document unsupported resource types. | Unsupported types and the structural-validation scope are documented in `docs/fhir-validation-and-hapi.md`. Offline tests cover `get_patient` request handling and unsupported-resource rejection. The live create/read-back test was skipped because HAPI is unavailable at `localhost:8080` and Docker is not installed in this environment. |

---

### Completion and handoff

Before marking a task complete, attach evidence such as a passing test, API response, screenshot, sample output, commit or validated FHIR resource.
Record blockers and dependencies clearly, then hand off the verified output to the relevant team member for integration.

---

## Recovery audit and status reconciliation — 2026-11-30

The statuses below are based on the current checkout and fresh verification in
this recovery pass. Existing checklist evidence above is historical unless
listed again here.

| Status | Requirement | Current evidence and remaining work |
| :--- | :--- | :--- |
| COMPLETED | Inspect repository, Git state, and migration state. | Worktree is on `develop`, at `ae71ba4`; the prior implementation remains uncommitted. The configured database reports Alembic revision `20261126_add_user_role` (head). No migration was created in this recovery pass. |
| PARTIALLY COMPLETED | Four-role RBAC. | The four roles are represented in the user model/schema and frontend route policy. Fresh tests cover role identity and selected audit, review, FHIR, settings, and ingestion policies. Ingestion now permits only Administrator and Interoperability Operator. A complete API endpoint-by-endpoint authorization matrix remains to be verified. |
| PARTIALLY COMPLETED | Handle unmapped terminology safely. | Lab observation codes now receive the LOINC URI only when found in `data/terminology/loinc/loinc_codes.csv`; unrecognized codes are preserved without claiming a LOINC system. Known and local-code cases pass `tests/test_fhir_observation.py`. Other clinical code systems are still pass-through and are not generally validated or translated. |
| NOT STARTED | Terminology UI/backend integration and persistent mapping decisions. | The UI currently uses client-side `useWork` state; no terminology API router or persisted mapping model was found. Do not treat demo content as backend integration. Define the mapping API and persistence contract before implementing it. |
| PARTIALLY COMPLETED | Analytics backend integration. | `GET /api/v1/dashboard/summary` aggregates PostgreSQL counts and HAPI resource counts, and the live Analytics page calls it. This recovery verified the database migration connection but did not exercise the authenticated dashboard endpoint against live application data; HAPI metrics remain unavailable while HAPI is offline. |
| PARTIALLY COMPLETED | Hospitals backend integration. | The live Hospitals page calls the dashboard summary and system-health endpoints and displays source-system counts plus global database/HAPI status. Per-hospital connectivity and exchange status are not backed by a hospital registry or dedicated API. |
| BLOCKED | Live HAPI FHIR submit/read-back. | `http://localhost:8080/fhir/metadata` timed out during this audit, and the `docker` command is unavailable. Live integration tests were not started; offline HAPI client tests passed. Start HAPI in an environment with Docker, then run the marked integration tests and verify read-back. |
| PARTIALLY COMPLETED | Frontend route verification. | Seventeen page routes were found under `frontend/app`; TypeScript checking passed and all 12 frontend RBAC/API contract tests passed. Browser-level page smoke testing was not run in this recovery pass. |
| COMPLETED | Offline ingestion, terminology, FHIR, and selected RBAC regression checks. | Fresh runs passed: 48 backend workflow/RBAC tests; 36 data-ingestion, normalization, FHIR, terminology, and offline-HAPI tests; 14 FHIR/terminology-validation tests; and 26 RBAC plus ingestion API tests after aligning the ingestion test identity to the Interoperability Operator role. Frontend type-check passed and 12 Node tests passed. These suites overlap and should not be summed. |

### Test-run recovery notes

- The previous task's exact interrupted test or command cannot be established:
  no durable execution log or active test process was found.
- `.pytest_cache` contains stale `lastfailed` entries, including a test node
  that is not present in the current `tests/test_rbac_roles.py`; this is not
  evidence that the prior task completed or was interrupted.
- The full test suite and live HAPI integration tests were not run in this
  recovery pass. The HAPI tests remain blocked by the unavailable service.
