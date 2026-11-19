from sqlalchemy.orm import Session

from backend.app.models.patient import ConcordPatient
from backend.app.models.clinical import (
    Encounter,
    Condition,
    Medication,
    Observation,
    VitalSign,
    Procedure,
    Allergy,
)

from backend.app.schemas.common_patient import (
    CommonPatient,
    Encounter as CommonEncounter,
    Condition as CommonCondition,
    Medication as CommonMedication,
    Observation as CommonObservation,
    VitalSigns as CommonVitalSigns,
    Procedure as CommonProcedure,
    Allergy as CommonAllergy,
)


def patient_model_to_common(
    patient: ConcordPatient,
    db: Session,
) -> CommonPatient:
    """
    Convert a Concord database patient and its clinical
    records into Concord's internal CommonPatient schema.
    """

    # --------------------------------------------------
    # 1. Load clinical records from PostgreSQL
    # --------------------------------------------------

    encounters = (
        db.query(Encounter)
        .filter(
            Encounter.concord_patient_id
            == patient.concord_patient_id
        )
        .all()
    )

    conditions = (
        db.query(Condition)
        .filter(
            Condition.concord_patient_id
            == patient.concord_patient_id
        )
        .all()
    )

    medications = (
        db.query(Medication)
        .filter(
            Medication.concord_patient_id
            == patient.concord_patient_id
        )
        .all()
    )

    observations = (
        db.query(Observation)
        .filter(
            Observation.concord_patient_id
            == patient.concord_patient_id
        )
        .all()
    )

    vital_signs = (
        db.query(VitalSign)
        .filter(
            VitalSign.concord_patient_id
            == patient.concord_patient_id
        )
        .all()
    )

    procedures = (
        db.query(Procedure)
        .filter(
            Procedure.concord_patient_id
            == patient.concord_patient_id
        )
        .all()
    )

    allergies = (
        db.query(Allergy)
        .filter(
            Allergy.concord_patient_id
            == patient.concord_patient_id
        )
        .all()
    )

    # --------------------------------------------------
    # 2. Convert database records → CommonPatient
    # --------------------------------------------------

    return CommonPatient(
        # -------------------------
        # Patient identity
        # -------------------------
        source_patient_id=str(
            patient.concord_patient_id
        ),
        concord_patient_id=str(
            patient.concord_patient_id
        ),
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

        # -------------------------
        # Encounters
        # -------------------------
        encounters=[
            CommonEncounter(
                encounter_id=str(item.encounter_id),
                type=item.encounter_type,
                encounter_date=item.encounter_date,
                reason=item.reason,
                status=item.status,
            )
            for item in encounters
        ],

        # -------------------------
        # Conditions
        # -------------------------
        conditions=[
            CommonCondition(
                diagnosis=item.diagnosis,
                code=item.code,
                description=item.description,
                status=item.status,
                onset_date=item.onset_date,
            )
            for item in conditions
        ],

        # -------------------------
        # Medications
        # -------------------------
        medications=[
            CommonMedication(
                medication=item.medication,
                code=item.code,
                dose=item.dose,
                unit=item.unit,
                route=item.route,
                frequency=item.frequency,
                status=item.status,
            )
            for item in medications
        ],

        # -------------------------
        # Observations
        # -------------------------
        observations=[
            CommonObservation(
                test=item.test,
                code=item.code,
                value=item.value,
                unit=item.unit,
                reference_range=item.reference_range,
                observation_date=item.observation_date,
            )
            for item in observations
        ],

        # -------------------------
        # Vital signs
        # -------------------------
        vital_signs=[
            CommonVitalSigns(
                blood_pressure=item.blood_pressure,
                heart_rate=item.heart_rate,
                temperature=item.temperature,
                respiratory_rate=item.respiratory_rate,
                spo2=item.spo2,
                weight=item.weight,
                height=item.height,
                vital_date=item.vital_date,
            )
            for item in vital_signs
        ],

        # -------------------------
        # Procedures
        # -------------------------
        procedures=[
            CommonProcedure(
                procedure=item.procedure,
                code=item.code,
                procedure_date=item.procedure_date,
                status=item.status,
            )
            for item in procedures
        ],

        # -------------------------
        # Allergies
        # -------------------------
        allergies=[
            CommonAllergy(
                allergen=item.allergen,
                reaction=item.reaction,
                severity=item.severity,
                status=item.status,
            )
            for item in allergies
        ],
    )