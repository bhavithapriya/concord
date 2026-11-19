from backend.app.services.data_ingestion import (
    load_hospital_a,
    normalize_hospital_a,
    validate_hospital_a_records,
    load_hospital_b,
    normalize_hospital_b,
    validate_hospital_b_records,
)
from backend.app.schemas.common_patient import CommonPatient


def test_hospital_a_ingestion_and_encounter_grouping():
    # 1. Load raw Hospital A CSV
    df = load_hospital_a()
    assert len(df) == 916, f"Expected 916 rows, got {len(df)}"

    # 2. Normalize: should group 916 rows across 480 unique patients
    records = normalize_hospital_a(df)
    assert len(records) == 480, f"Expected 480 unique patients, got {len(records)}"

    # 3. Validate into CommonPatient schemas
    patients = validate_hospital_a_records(records)
    assert len(patients) == 480, f"Expected 480 validated patients, got {len(patients)}"
    assert all(isinstance(p, CommonPatient) for p in patients)

    # 4. Total encounters aggregated across all 480 patients should be exactly 916
    total_encounters = sum(len(p.encounters) for p in patients)
    assert total_encounters == 916, f"Expected 916 encounters, got {total_encounters}"

    # 5. Check a known multi-encounter patient (HOSP-A-002 has 3 encounters)
    p002 = next((p for p in patients if p.source_patient_id == "HOSP-A-002"), None)
    assert p002 is not None
    assert len(p002.encounters) == 3, f"Expected 3 encounters for HOSP-A-002, got {len(p002.encounters)}"
    encounter_ids = {e.encounter_id for e in p002.encounters}
    assert encounter_ids == {"HOSP-A-002-E1", "HOSP-A-002-E2", "HOSP-A-002-E3"}


def test_hospital_b_ingestion():
    # 1. Load raw Hospital B JSON
    raw_b = load_hospital_b()
    assert len(raw_b) == 480, f"Expected 480 patients in Hospital B, got {len(raw_b)}"

    # 2. Normalize and validate
    records_b = normalize_hospital_b(raw_b)
    assert len(records_b) == 480

    patients_b = validate_hospital_b_records(records_b)
    assert len(patients_b) == 480
    assert all(isinstance(p, CommonPatient) for p in patients_b)
