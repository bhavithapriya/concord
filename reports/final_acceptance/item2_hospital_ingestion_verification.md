# Final Acceptance Testing — Item 2: Hospital A/B Frontend Ingestion Verification

**Date:** 2026-11-30  
**Environment:** Frontend `http://localhost:3000/ingestion`, Backend `http://127.0.0.1:8000`, PostgreSQL `localhost:5432`.

## 1. Fixture Verification (`PASS`)
- `data/synthetic/concord_edge_cases_hospital_a.csv`: **901 bytes** (present).
- `data/synthetic/concord_edge_cases_hospital_b.json`: **837 bytes** (present).

## 2. Browser & Backend Verification
| Check | Hospital A (CSV) | Hospital B (JSON) | Notes |
| :--- | :--- | :--- | :--- |
| `/ingestion` Route Render | **PASS** | **PASS** | Verified in Chrome CDP (`127.0.0.1:9222`, `location.pathname == /ingestion`). |
| Interactive File Upload & Process Data | **NOT TESTED** | **NOT TESTED** | Not executed interactively to avoid mutating existing DB records. |
| Backend Ingestion & Persistence | **PASS** | **PASS** | Verified in `tests/test_data_ingestion.py` & `tests/test_patient_ingestion_workflow.py` (included in 244/244 `pytest -q` pass). |
| Ingestion RBAC (`Admin` / `Operator` 200, `Reviewer` / `Auditor` 403) | **PASS** | **PASS** | Verified in `tests/test_rbac_roles.py`. |
