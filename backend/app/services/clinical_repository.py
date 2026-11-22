import re
from dataclasses import dataclass, field
from uuid import UUID

from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.models.clinical import (
    Allergy,
    Condition,
    Encounter,
    Medication,
    Observation,
    Procedure,
)
from app.schemas.common_patient import CommonPatient


@dataclass(frozen=True)
class ClinicalValidationIssue:
    resource_type: str
    record_number: int
    field: str
    message: str


@dataclass
class ClinicalPersistenceResult:
    saved: dict[str, int] = field(
        default_factory=lambda: {
            "encounters": 0,
            "conditions": 0,
            "medications": 0,
            "observations": 0,
            "procedures": 0,
            "allergies": 0,
            "vital_signs": 0,
        }
    )
    rejected: list[ClinicalValidationIssue] = field(default_factory=list)


def _has_values(item: BaseModel) -> bool:
    return any(
        value is not None and (not isinstance(value, str) or value.strip())
        for value in item.model_dump().values()
    )


def save_clinical_records(
    db: Session,
    patient: CommonPatient,
    concord_patient_id: UUID,
) -> ClinicalPersistenceResult:
    """Stage supported clinical resources without committing the session."""
    result = ClinicalPersistenceResult()

    for index, item in enumerate(patient.encounters, start=1):
        if not _has_values(item):
            continue
        if not item.encounter_date:
            result.rejected.append(
                ClinicalValidationIssue(
                    "encounter", index, "encounter_date", "Encounter date is required."
                )
            )
            continue
        db.add(
            Encounter(
                concord_patient_id=concord_patient_id,
                encounter_type=(item.type or "").strip() or "unknown",
                encounter_date=item.encounter_date,
                reason=item.reason,
                status=(item.status or "").strip() or "unknown",
            )
        )
        result.saved["encounters"] += 1

    for index, item in enumerate(patient.conditions, start=1):
        if not _has_values(item):
            continue
        if not item.diagnosis or not item.diagnosis.strip():
            result.rejected.append(
                ClinicalValidationIssue(
                    "condition", index, "diagnosis", "Diagnosis is required."
                )
            )
            continue
        db.add(
            Condition(
                concord_patient_id=concord_patient_id,
                diagnosis=item.diagnosis.strip(),
                code=item.code,
                description=item.description,
                status=item.status,
                onset_date=item.onset_date,
            )
        )
        result.saved["conditions"] += 1

    for index, item in enumerate(patient.medications, start=1):
        if not _has_values(item):
            continue
        if not item.medication or not item.medication.strip():
            result.rejected.append(
                ClinicalValidationIssue(
                    "medication", index, "medication", "Medication name is required."
                )
            )
            continue
        db.add(
            Medication(
                concord_patient_id=concord_patient_id,
                medication=item.medication.strip(),
                code=item.code,
                dose=item.dose,
                unit=item.unit,
                route=item.route,
                frequency=item.frequency,
                status=item.status,
            )
        )
        result.saved["medications"] += 1

    for index, item in enumerate(patient.observations, start=1):
        if not _has_values(item):
            continue
        if not item.test or not item.test.strip():
            result.rejected.append(
                ClinicalValidationIssue(
                    "observation", index, "test", "Observation name is required."
                )
            )
            continue
        db.add(
            Observation(
                concord_patient_id=concord_patient_id,
                test=item.test.strip(),
                code=item.code,
                value=item.value,
                unit=item.unit,
                reference_range=item.reference_range,
                observation_date=item.observation_date,
            )
        )
        result.saved["observations"] += 1

    for index, item in enumerate(patient.procedures, start=1):
        if not _has_values(item):
            continue
        if not item.procedure or not item.procedure.strip():
            result.rejected.append(
                ClinicalValidationIssue(
                    "procedure", index, "procedure", "Procedure name is required."
                )
            )
            continue
        db.add(
            Procedure(
                concord_patient_id=concord_patient_id,
                procedure=item.procedure.strip(),
                code=item.code,
                procedure_date=item.procedure_date,
                status=item.status,
            )
        )
        result.saved["procedures"] += 1

    for index, item in enumerate(patient.allergies, start=1):
        if not _has_values(item):
            continue
        if not item.allergen or not item.allergen.strip():
            result.rejected.append(
                ClinicalValidationIssue(
                    "allergy", index, "allergen", "Allergen is required."
                )
            )
            continue
        db.add(
            Allergy(
                concord_patient_id=concord_patient_id,
                allergen=item.allergen.strip(),
                reaction=item.reaction,
                severity=item.severity,
                status=item.status,
            )
        )
        result.saved["allergies"] += 1

    for index, item in enumerate(patient.vital_signs, start=1):
        if not _has_values(item):
            continue
        saved = 0
        if item.blood_pressure and item.blood_pressure.strip():
            match = re.fullmatch(
                r"\s*(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)\s*",
                item.blood_pressure,
            )
            if match:
                for label, value in zip(
                    ("Blood pressure systolic", "Blood pressure diastolic"),
                    match.groups(),
                ):
                    db.add(
                        Observation(
                            concord_patient_id=concord_patient_id,
                            test=label,
                            value=float(value),
                            unit="mmHg",
                            observation_date=item.vital_date,
                        )
                    )
                    saved += 1
            else:
                result.rejected.append(
                    ClinicalValidationIssue(
                        "vital_sign",
                        index,
                        "blood_pressure",
                        "Blood pressure must contain systolic/diastolic values.",
                    )
                )

        for attribute, label, unit in (
            ("heart_rate", "Heart rate", "bpm"),
            ("temperature", "Temperature", None),
            ("respiratory_rate", "Respiratory rate", "breaths/min"),
            ("spo2", "SpO2", "%"),
            ("weight", "Weight", item.weight_unit),
            ("height", "Height", item.height_unit),
        ):
            value = getattr(item, attribute)
            if value is not None:
                db.add(
                    Observation(
                        concord_patient_id=concord_patient_id,
                        test=label,
                        value=value,
                        unit=unit,
                        observation_date=item.vital_date,
                    )
                )
                saved += 1

        result.saved["vital_signs"] += saved
        result.saved["observations"] += saved

    return result
