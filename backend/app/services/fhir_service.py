from backend.app.models.patient import ConcordPatient
from backend.app.schemas.common_patient import CommonPatient


def patient_model_to_common(
    patient: ConcordPatient,
) -> CommonPatient:
    """
    Convert a Concord database patient into
    Concord's internal CommonPatient schema.
    """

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