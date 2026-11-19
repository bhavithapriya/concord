from uuid import UUID

from sqlalchemy.orm import Session

from backend.app.models.clinical import (
    Allergy,
    Condition,
    Encounter,
    Medication,
    Observation,
    Procedure,
    VitalSign,
)
from backend.app.models.patient import ConcordPatient
from backend.app.models.patient_source import PatientSource


CLINICAL_MODELS = (
    Encounter,
    Condition,
    Medication,
    Observation,
    VitalSign,
    Procedure,
    Allergy,
)


def apply_reviewed_identity_decision(
    db: Session,
    source_a_record_id: UUID,
    source_b_record_id: UUID,
    decision: str,
) -> UUID | None:
    if decision != "MATCH":
        return None

    source_a = db.get(PatientSource, source_a_record_id)
    source_b = db.get(PatientSource, source_b_record_id)
    if source_a is None or source_b is None:
        raise LookupError("One or both source records were not found")
    if source_a.source_record_id == source_b.source_record_id:
        raise ValueError("A source record cannot be matched to itself")
    if source_a.source_system == source_b.source_system:
        raise ValueError("A cross-hospital match requires different source systems")

    canonical_id = source_a.concord_patient_id
    duplicate_id = source_b.concord_patient_id
    if canonical_id == duplicate_id:
        return canonical_id

    canonical_patient = db.get(ConcordPatient, canonical_id)
    duplicate_patient = db.get(ConcordPatient, duplicate_id)
    if canonical_patient is None or duplicate_patient is None:
        raise LookupError("A Concord patient for a source record was not found")

    for field in (
        "date_of_birth",
        "middle_name",
        "phone",
        "email",
        "address",
        "postal_code",
        "marital_status",
    ):
        if not getattr(canonical_patient, field):
            value = getattr(duplicate_patient, field)
            if value:
                setattr(canonical_patient, field, value)

    db.query(PatientSource).filter(
        PatientSource.concord_patient_id == duplicate_id
    ).update(
        {PatientSource.concord_patient_id: canonical_id},
        synchronize_session=False,
    )

    for model in CLINICAL_MODELS:
        db.query(model).filter(
            model.concord_patient_id == duplicate_id
        ).update(
            {model.concord_patient_id: canonical_id},
            synchronize_session=False,
        )

    db.delete(duplicate_patient)
    return canonical_id
