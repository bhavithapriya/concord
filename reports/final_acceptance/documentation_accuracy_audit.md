# Concord — Academic Documentation Accuracy Audit

**Date:** 2026-11-30  
**Mode:** Read-Only Verification  
**Final Audit Status:** **PARTIAL**

## 1. Executive Assessment
The documentation set (`docs/SYSTEM_ARCHITECTURE.md`, `PROJECT_COMPLETION_STATUS.md`, `FINAL_PRESENTATION_OUTLINE.md`, `MILESTONE_8_DOCUMENTATION_REPORT.md`, and `reports/final_acceptance/item1..item6*.md`) accurately reflects the Concord architecture, test counts (`244 passed, 0 failed, 6 skipped` in `pytest -q`, `23` HAPI/FHIR tests, `5/5` PostgreSQL concurrency tests, `11/11` RBAC tests), and conditional acceptance. However, `PROJECT_COMPLETION_STATUS.md` and `FINAL_PRESENTATION_OUTLINE.md` should more explicitly surface that hospital-level tenant isolation is `NOT IMPLEMENTED`, that the 14-case evaluation report (`docs/evidence/milestone2_evaluation_report.json`) reflects `BASELINE_DATASET_EXPECTATIONS` rather than a live 14-case Nemotron run, and that multi-role browser form workflows remain `NOT TESTED`.

## 2. Claim-by-Claim Verification Table
| Documented Claim | Actual Code / Test Evidence | Status |
| :--- | :--- | :--- |
| Full backend regression: 244 passed, 0 failed, 6 skipped | Verified in `pytest -q` with live PostgreSQL (`localhost:5432`) and HAPI (`localhost:8080`). | **PASS** |
| PostgreSQL concurrency: 5/5 passed | Verified in `tests/test_reviews_pg_concurrency.py` (`with_for_update()`, unique `match_result_id`). | **PASS** |
| Live HAPI FHIR R4 interoperability | Verified via `GET http://localhost:8080/fhir/metadata` (HTTP 200, FHIR 4.0.1, 146 resources) and 23 HAPI/FHIR tests (`tests/test_hapi_*.py`, `tests/test_fhir_*.py`). | **PASS** |
| Four-role RBAC | Verified at API level in `tests/test_rbac_roles.py` (11/11) and `tests/test_terminology_api.py` (3/3); browser-verified only for `Administrator` (`item1_multi_role_browser_verification.md`). | **PARTIAL** |
| 14-case AI evaluation metrics | `docs/evidence/milestone2_evaluation_report.json` & `ai/evaluation/metrics.py` (`tests/test_evaluation_metrics.py` 9/9) reflect `BASELINE_DATASET_EXPECTATIONS`, **not** a live 14-case Nemotron execution. | **PARTIAL** |
| Hospital-level tenant isolation | `backend/app/models/user.py` has no `hospital_id`/`source_system` scoping (`item6_hospital_isolation_mapping_verification.md`). | **NOT IMPLEMENTED** |
| Interactive browser workflows (ingestion, review, terminology) | Routes rendered in Chrome CDP (`127.0.0.1:9222`), but interactive live-DB form submissions were skipped to preserve DB state (`item2`, `item3`, `item4`). | **NOT TESTED** |
| Authenticated API performance benchmarks | Only `GET /api/v1/health` and unauthenticated `401` `GET /api/v1/patients/` were benchmarked (`item5_performance_benchmark.md`). | **PARTIAL** |

## 3. Academic Presentation Risks & Recommended Corrections (Not Applied)
1. **Clarify Hospital Isolation vs. Cross-Hospital Matching:** Explicitly state in `FINAL_PRESENTATION_OUTLINE.md` and `PROJECT_COMPLETION_STATUS.md` that Concord implements cross-hospital provenance (`PatientSource`) and four-role RBAC, while per-hospital user tenant isolation is **NOT IMPLEMENTED**.
2. **Clarify 14-Case Evaluation Source:** Explicitly label the 14-case metrics in `FINAL_PRESENTATION_OUTLINE.md` as `BASELINE_DATASET_EXPECTATIONS` (small synthetic baseline, not clinical validation or a live 14-case Nemotron run).
3. **Clarify Browser & Benchmark Scope:** Note that `Clinical Reviewer`, `Interoperability Operator`, and `Auditor` browser sessions, interactive browser form submissions, and authenticated API latency benchmarks remain `NOT TESTED`.
4. **Security Limitation (`SEC-03`):** Keep application-layer rate limiting documented as a reverse-proxy/production requirement.
