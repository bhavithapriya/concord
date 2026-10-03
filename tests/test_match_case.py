from backend.app.services.data_ingestion import (
    load_hospital_a,
    load_hospital_b,
    normalize_hospital_a,
    normalize_hospital_b,
)

from backend.app.services.ai_matching import run_patient_matching
from backend.app.schemas.common_patient import CommonPatient


# --------------------------------------------------
# 1. Load Hospital A data
# --------------------------------------------------

hospital_a_raw = load_hospital_a()
hospital_a_records = normalize_hospital_a(hospital_a_raw)


# --------------------------------------------------
# 2. Load Hospital B data
# --------------------------------------------------

hospital_b_raw = load_hospital_b()
hospital_b_records = normalize_hospital_b(hospital_b_raw)


# --------------------------------------------------
# 3. Select the known MATCH pair
# --------------------------------------------------

patient_a = next(
    patient
    for patient in hospital_a_records
    if patient["source_patient_id"] == "HOSP-A-301"
)

patient_b = next(
    patient
    for patient in hospital_b_records
    if patient["source_patient_id"] == "HOSP-B-501"
)


# Convert dictionaries into CommonPatient objects
patient_a = CommonPatient.model_validate(patient_a)
patient_b = CommonPatient.model_validate(patient_b)


# --------------------------------------------------
# 4. Run Concord AI matching
# --------------------------------------------------

result = run_patient_matching(
    patient_a,
    patient_b,
)


# --------------------------------------------------
# 5. Print the result
# --------------------------------------------------

print("\n==============================")
print("CONCORD MATCH TEST")
print("==============================")

print("Hospital A:", patient_a.source_patient_id)
print("Hospital B:", patient_b.source_patient_id)

print("\nDecision:", result["match_result"])
print("Confidence:", result["confidence"])

print("\nComparison:")
print(result["comparison"])

print("\nEvidence:")
print(result["evidence"])