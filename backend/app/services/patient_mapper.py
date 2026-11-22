from uuid import UUID

from sqlalchemy.orm import Session

from app.models.patient import ConcordPatient
from app.models.patient_source import PatientSource
from app.models.clinical import (
    Encounter as DBEncounter,
    Condition as DBCondition,
    Medication as DBMedication,
    Observation as DBObservation,
    VitalSign as DBVitalSign,
    Procedure as DBProcedure,
    Allergy as DBAllergy,
)
from app.schemas.common_patient import (
    CommonPatient,
    Encounter,
    Condition,
    Medication,
    Observation,
    VitalSigns,
    Procedure,
    Allergy,
)


def db_patient_to_common_patient(
    db: Session,
    source_record: PatientSource,
) -> CommonPatient:
    """
    Convert a hospital source record and its associated
    Concord demographic and clinical records into CommonPatient.
    """

    concord_patient = db.get(
        ConcordPatient,
        source_record.concord_patient_id,
    )

    if concord_patient is None:
        raise LookupError("Associated Concord patient not found.")

    patient_id = concord_patient.concord_patient_id

    encounters = db.query(DBEncounter).filter(
        DBEncounter.concord_patient_id == patient_id
    ).all()

    conditions = db.query(DBCondition).filter(
        DBCondition.concord_patient_id == patient_id
    ).all()

    medications = db.query(DBMedication).filter(
        DBMedication.concord_patient_id == patient_id
    ).all()

    observations = db.query(DBObservation).filter(
        DBObservation.concord_patient_id == patient_id
    ).all()

    vital_signs = db.query(DBVitalSign).filter(
        DBVitalSign.concord_patient_id == patient_id
    ).all()

    procedures = db.query(DBProcedure).filter(
        DBProcedure.concord_patient_id == patient_id
    ).all()

    allergies = db.query(DBAllergy).filter(
        DBAllergy.concord_patient_id == patient_id
    ).all()

    return CommonPatient(
        source_patient_id=source_record.source_patient_id,
        concord_patient_id=str(patient_id),

        first_name=concord_patient.first_name,
        last_name=concord_patient.last_name,
        middle_name=concord_patient.middle_name,
        date_of_birth=concord_patient.date_of_birth,
        gender=concord_patient.gender,
        phone=concord_patient.phone,
        email=concord_patient.email,
        address=concord_patient.address,
        postal_code=concord_patient.postal_code,
        marital_status=concord_patient.marital_status,

        encounters=[
            Encounter(
                encounter_id=str(item.encounter_id),
                type=item.encounter_type,
                encounter_date=item.encounter_date,
                reason=item.reason,
                status=item.status,
            )
            for item in encounters
        ],

        conditions=[
            Condition(
                diagnosis=item.diagnosis,
                code=item.code,
                description=item.description,
                status=item.status,
                onset_date=item.onset_date,
            )
            for item in conditions
        ],

        medications=[
            Medication(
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

        observations=[
            Observation(
                test=item.test,
                code=item.code,
                value=item.value,
                unit=item.unit,
                reference_range=item.reference_range,
                observation_date=item.observation_date,
            )
            for item in observations
        ],

        vital_signs=[
            VitalSigns(
                blood_pressure=item.blood_pressure,
                heart_rate=item.heart_rate,
                temperature=item.temperature,
                respiratory_rate=item.respiratory_rate,
                spo2=item.spo2,
                weight=item.weight,
                weight_unit=item.weight_unit,
                height=item.height,
                height_unit=item.height_unit,
                vital_date=item.vital_date,
            )
            for item in vital_signs
        ],

        procedures=[
            Procedure(
                procedure=item.procedure,
                code=item.code,
                procedure_date=item.procedure_date,
                status=item.status,
            )
            for item in procedures
        ],

        allergies=[
            Allergy(
                allergen=item.allergen,
                reaction=item.reaction,
                severity=item.severity,
                status=item.status,
            )
            for item in allergies
        ],

    )