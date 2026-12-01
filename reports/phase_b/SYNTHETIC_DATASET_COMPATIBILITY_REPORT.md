# Synthetic Dataset Compatibility Report

**Date**: 2026-11-30  
**Datasets Evaluated**:
- `tests/fixtures/synthetic_matching/hospital_a_synthetic.csv`
- `tests/fixtures/synthetic_matching/hospital_b_synthetic.json`
- `tests/fixtures/synthetic_matching/ground_truth_pairs.json`

**Safety**: No records were ingested into `concord_db`; no existing patient records, validation rules, or matching algorithms were modified.

---

## 1. Summary Verdicts

| Target | Verdict | Details |
|---|---|---|
| **Hospital A CSV** (`hospital_a_synthetic.csv`) | **PASS** | Updated `Full_Name` → `First_Name, Last_Name`; backend `_parse_hospital_a` parsed `100` records from `100` rows with `0` errors. |
| **Hospital B JSON** (`hospital_b_synthetic.json`) | **PASS** | Backend `_parse_hospital_b` parsed `100` records from `100` rows with `0` errors. |
| **Frontend Local Validation** (`frontend/tests/synthetic-matching-validation.test.js`) | **PASS** | `2 passed` (`100` valid records each; `0` errors; `guessMap` auto-maps `First_Name` for `Name`). |
| **Backend Ingestion Test Suite** (`tests/test_ingestion_api.py`) | **PASS** | `11 passed` in `42.95s`. |

---

## 2. Detailed Compatibility Findings

### 2.1 Hospital A CSV (`hospital_a_synthetic.csv`) — **PASS**
- **Backend Parser**: `backend/app/services/ingestion.py` (`_parse_hospital_a`) requires the columns `Patient_ID`, `First_Name`, `Last_Name`, `DOB`, and `Gender`.
- **Actual Result**: After splitting `Full_Name` into `First_Name` and `Last_Name`, `_parse_hospital_a` returned `100` `CommonPatient` records from `100` CSV rows with `0` errors.
- **Identifier Uniqueness**: `100` unique `HOSP-A-001`..`HOSP-A-100` IDs (verified locally and in frontend unit tests).

### 2.2 Hospital B JSON (`hospital_b_synthetic.json`) — **PASS**
- **Backend Parser**: `backend/app/services/ingestion.py` (`_parse_hospital_b`) expects a JSON list of objects with `MRN` and `patient` (`name`, `dob`, `gender`, `phone`, `address`).
- **Actual Result**: `_parse_hospital_b` returned `100` `CommonPatient` records from `100` input objects with `0` validation errors.
- **Missing Phone Numbers & Imperfect Identifiers**:
  - `14` records with empty `phone` (`8` `missing_phone` + `6` `incomplete_demographics`) and `6` with empty `address` were accepted without error by `_parse_hospital_b`.
  - `100` unique `HOSP-B-001`..`HOSP-B-100` MRNs (no duplicates).

---

## 3. Frontend vs. Backend Validation Differences
1. **Hospital A Name Columns**:
   - **Frontend** (`frontend/lib/ingest.ts` `guessMap`): auto-maps `Name` from `["full_name", "patient_name", "name"]`. It does **not** auto-map `First_Name` + `Last_Name` into a single `Name` column.
   - **Backend** (`backend/app/services/ingestion.py` `_parse_hospital_a`): strictly requires separate `First_Name` and `Last_Name` columns and rejects `Full_Name`-only CSVs.
2. **Phone Number Warnings**:
   - **Frontend** (`runDataset`): emits a non-blocking warning (`"Phone is missing"`) for records with empty phone numbers (`14` warnings on `hospital_b_synthetic.json`).
   - **Backend** (`_parse_hospital_b`): accepts missing/empty `phone` with `0` errors.

---

## 4. Existing Backend Validation Test Results
- Command: `.venv\Scripts\python.exe -m pytest tests/test_ingestion_api.py -q`
- Result: **11 passed, 1 warning** (`58.94s`).
