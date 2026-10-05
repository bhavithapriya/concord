from uuid import UUID

from sqlalchemy.orm import Session

from backend.app.models.clinical import (
    Encounter,
    Condition,
    Medication,
    Observation,
    Procedure,
    Allergy,
)
from backend.app.schemas.common_patient import CommonPatient


def save_clinical_records(
    db: Session,
    patient: CommonPatient,
    concord_patient_id: UUID,
) -> None:
    """
    Persist the clinical records from a CommonPatient
    into Concord's PostgreSQL clinical tables.
    """

    for item in patient.encounters:
     if not item.encounter_date:
        continue

    db.add(
            Encounter(
                concord_patient_id=concord_patient_id,
                encounter_type=item.type or "unknown",
                encounter_date=item.encounter_date,
                reason=item.reason,
                status=item.status or "unknown",
            )
        )

    for item in patient.conditions:
        if not item.diagnosis:
            continue

        db.add(
            Condition(
                concord_patient_id=concord_patient_id,
                diagnosis=item.diagnosis,
                code=item.code,
                description=item.description,
                status=item.status,
                onset_date=item.onset_date,
            )
        )

    for item in patient.medications:
        if not item.medication:
            continue

        db.add(
            Medication(
                concord_patient_id=concord_patient_id,
                medication=item.medication,
                code=item.code,
                dose=item.dose,
                unit=item.unit,
                route=item.route,
                frequency=item.frequency,
                status=item.status,
            )
        )

    for item in patient.observations:
        if not item.test:
            continue

        db.add(
            Observation(
                concord_patient_id=concord_patient_id,
                test=item.test,
                code=item.code,
                value=item.value,
                unit=item.unit,
                reference_range=item.reference_range,
                observation_date=item.observation_date,
            )
        )

    for item in patient.procedures:
        if not item.procedure:
            continue

        db.add(
            Procedure(
                concord_patient_id=concord_patient_id,
                procedure=item.procedure,
                code=item.code,
                procedure_date=item.procedure_date,
                status=item.status,
            )
        )

    for item in patient.allergies:
        if not item.allergen:
            continue

        db.add(
            Allergy(
                concord_patient_id=concord_patient_id,
                allergen=item.allergen,
                reaction=item.reaction,
                severity=item.severity,
                status=item.status,
            )
        )

    db.commit()