from uuid import uuid4

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.app.models.patient import ConcordPatient
from backend.app.models.patient_source import PatientSource
from backend.app.schemas.common_patient import CommonPatient
from backend.app.services.clinical_repository import save_clinical_records


def ingest_source_patients(
    db: Session,
    source_system: str,
    patients: list[CommonPatient],
) -> dict:
    source_system = source_system.strip().lower()
    if source_system not in {"hospital_a", "hospital_b"}:
        raise ValueError("source_system must be hospital_a or hospital_b")

    incoming_ids = [patient.source_patient_id.strip() for patient in patients]
    if any(not source_id for source_id in incoming_ids):
        raise ValueError("Every source patient must have a source_patient_id")
    if len(incoming_ids) != len(set(incoming_ids)):
        raise ValueError("Duplicate source_patient_id in ingestion batch")

    existing_sources = (
        db.query(PatientSource)
        .filter(PatientSource.source_system == source_system)
        .all()
    )
    existing_by_id = {
        source.source_patient_id: source
        for source in existing_sources
    }

    source_records = []
    imported_count = 0

    try:
        for patient, source_patient_id in zip(patients, incoming_ids):
            existing = existing_by_id.get(source_patient_id)
            if existing:
                source_records.append(
                    {
                        "source_record_id": existing.source_record_id,
                        "concord_patient_id": existing.concord_patient_id,
                        "source_system": existing.source_system,
                        "source_patient_id": existing.source_patient_id,
                    }
                )
                continue

            concord_patient_id = uuid4()
            source_record_id = uuid4()
            concord_patient = ConcordPatient(
                concord_patient_id=concord_patient_id,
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
            source = PatientSource(
                source_record_id=source_record_id,
                concord_patient_id=concord_patient_id,
                source_system=source_system,
                source_patient_id=source_patient_id,
            )
            db.add_all([concord_patient, source])
            save_clinical_records(
                db,
                patient,
                concord_patient_id,
                commit=False,
            )
            existing_by_id[source_patient_id] = source
            source_records.append(
                {
                    "source_record_id": source_record_id,
                    "concord_patient_id": concord_patient_id,
                    "source_system": source_system,
                    "source_patient_id": source_patient_id,
                }
            )
            imported_count += 1

        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise

    return {
        "source_system": source_system,
        "imported_count": imported_count,
        "existing_count": len(patients) - imported_count,
        "source_records": source_records,
    }
