from backend.app.schemas.common_patient import CommonPatient


def common_patient_to_fhir_conditions(
    patient: CommonPatient,
) -> list[dict]:
    """
    Convert Concord Conditions into FHIR R4 Condition resources.
    """

    conditions = []

    for index, condition in enumerate(patient.conditions, start=1):

        if not condition.diagnosis:
            continue

        fhir_condition = {
            "resourceType": "Condition",
            "id": (
                f"{patient.concord_patient_id}-condition-{index}"
            ),
            "subject": {
                "reference": (
                    f"Patient/"
                    f"{patient.concord_patient_id or patient.source_patient_id}"
                )
            },
            "code": {
                "text": condition.description or condition.diagnosis
            },
        }

        if condition.code:
            fhir_condition["code"]["coding"] = [
                {
                    "code": condition.code,
                    "display": condition.description or condition.diagnosis,
                }
            ]

        if condition.status:
            fhir_condition["clinicalStatus"] = {
                "text": condition.status
            }

        if condition.onset_date:
            fhir_condition["onsetDateTime"] = (
                condition.onset_date.isoformat()
            )

        conditions.append(fhir_condition)

    return conditions