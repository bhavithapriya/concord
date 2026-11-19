from backend.app.models.patient import ConcordPatient
from backend.app.models.patient_source import PatientSource
from backend.app.schemas.common_patient import CommonPatient


def db_patient_to_common_patient(
    patient: ConcordPatient,
) -> CommonPatient:

    return CommonPatient(
        source_patient_id=str(patient.concord_patient_id),
        concord_patient_id=str(patient.concord_patient_id),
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


def source_patient_to_common_patient(
    source: PatientSource,
    patient: ConcordPatient,
) -> CommonPatient:
    common_patient = db_patient_to_common_patient(patient)
    return common_patient.model_copy(
        update={"source_patient_id": source.source_patient_id}
    )