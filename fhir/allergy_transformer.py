from backend.app.schemas.common_patient import CommonPatient


def common_patient_to_fhir_allergies(
    patient: CommonPatient,
) -> list[dict]:

    allergies = []

    for index, allergy in enumerate(patient.allergies, start=1):

        if not allergy.allergen:
            continue

        fhir_allergy = {
            "resourceType": "AllergyIntolerance",
            "id": f"{patient.concord_patient_id}-allergy-{index}",
            "patient": {
                "reference": (
                    f"Patient/"
                    f"{patient.concord_patient_id or patient.source_patient_id}"
                )
            },
            "code": {
                "text": allergy.allergen,
            },
        }

        if allergy.status:
            fhir_allergy["clinicalStatus"] = {
                "text": allergy.status
            }

        if allergy.severity:
            fhir_allergy["criticality"] = allergy.severity

        if allergy.reaction:
            fhir_allergy["reaction"] = [
                {
                    "manifestation": [
                        {
                            "text": allergy.reaction
                        }
                    ]
                }
            ]

        allergies.append(fhir_allergy)

    return allergies