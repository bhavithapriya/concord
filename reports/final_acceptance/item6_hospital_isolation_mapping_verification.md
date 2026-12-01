# Final Acceptance Testing — Item 6: Hospital-Level Isolation & Source-to-Canonical Mapping Verification

**Date:** 2026-11-30  
**Environment:** PostgreSQL `localhost:5432`, Backend `http://127.0.0.1:8000`.

## 1. Hospital Isolation Architecture (`NOT IMPLEMENTED` for Tenant-Level User Scoping)
- `User` (`backend/app/models/user.py`) has `role` (`Administrator`, `Clinical Reviewer`, `Interoperability Operator`, `Auditor`) and `is_admin`, **without** a `hospital_id` or `source_system` assignment or user-to-hospital join table.
- **Security Gap:** Concord enforces **four-role RBAC** across endpoints, not per-hospital tenant isolation (e.g., restricting a user to Hospital A records only vs. Hospital B records).
- **Provenance Enforcement:** `PatientSource` (`backend/app/models/patient_source.py`) enforces `UniqueConstraint("source_system", "source_patient_id")` and `NOT NULL` foreign key `concord_patient_id -> concord_patients.concord_patient_id`.

## 2. Read-Only PostgreSQL Integrity Check (`PASS`)
| Metric | Observed Count | Status |
| :--- | :--- | :--- |
| `concord_patients` | 767 | **VERIFIED** |
| `patient_sources` | 754 | **VERIFIED** |
| Orphaned `patient_sources` | 0 | **PASS** |
| Duplicate `(source_system, source_patient_id)` | 0 | **PASS** |
| `match_results` | 4 | **VERIFIED** |
| `review_records` | 1 | **VERIFIED** |

## 3. Cross-Hospital Matching & Identity Safety (`PASS`)
- Verified in `tests/test_e2e_workflow_integration.py`, `tests/test_reviews.py`, and `tests/test_reviews_pg_concurrency.py` (5/5): `NO_MATCH` and `REVIEW` never merge identities, unresolved identities cannot be exported to FHIR, and `ReviewRecord.match_result_id` is unique.
