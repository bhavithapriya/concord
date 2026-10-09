from backend.app.core.database import SessionLocal
from backend.app.models.patient import ConcordPatient
from backend.app.services.data_ingestion import (
    load_hospital_a,
    normalize_hospital_a,
    validate_hospital_a_records,
)
from backend.app.services.clinical_repository import save_clinical_records


# Load and validate Hospital A
df = load_hospital_a()
records = normalize_hospital_a(df)
patients = validate_hospital_a_records(records)

# Select HOSP-A-001
patient = next(
    p for p in patients
    if p.source_patient_id == "HOSP-A-001"
)

db = SessionLocal()

try:
    # Create a temporary Concord patient
    concord_patient = ConcordPatient(
        first_name=patient.first_name,
        last_name=patient.last_name,
        middle_name=patient.middle_name,
        date_of_birth=patient.date_of_birth,
        gender=patient.gender,
        phone=patient.phone,
        email=patient.email,
        address=patient.address,
        postal_code=patient.postal_code,
        marital_status=patient.marital_status,
    )

    db.add(concord_patient)
    db.commit()
    db.refresh(concord_patient)

    # Save clinical records
    save_clinical_records(
        db=db,
        patient=patient,
        concord_patient_id=concord_patient.concord_patient_id,
    )

    print("SUCCESS")
    print("Source Patient:", patient.source_patient_id)
    print("Concord Patient:", concord_patient.concord_patient_id)

finally:
    db.close()