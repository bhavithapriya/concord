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
                "text": (
                    condition.description
                    or condition.diagnosis
                )
            },
        }

        if condition.code:
            fhir_condition["code"]["coding"] = [
                {
                    "code": condition.code,
                    "display": (
                        condition.description
                        or condition.diagnosis
                    ),
                }
            ]

        # Normalize source condition status to FHIR R4 clinicalStatus
        if condition.status:
            source_status = condition.status.strip().lower()

            status_mapping = {
                "active": "active",
                "inactive": "inactive",
                "resolved": "resolved",
                "recurrence": "recurrence",
                "relapse": "recurrence",
            }

            fhir_status = status_mapping.get(
                source_status,
                "active",
            )

            fhir_condition["clinicalStatus"] = {
                "coding": [
                    {
                        "system": (
                            "http://terminology.hl7.org/"
                            "CodeSystem/condition-clinical"
                        ),
                        "code": fhir_status,
                    }
                ],
                "text": fhir_status,
            }

        if condition.onset_date:
            fhir_condition["onsetDateTime"] = (
                condition.onset_date.isoformat()
            )

        conditions.append(fhir_condition)

    return conditions