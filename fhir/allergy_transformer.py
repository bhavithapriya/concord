from app.schemas.common_patient import CommonPatient


def common_patient_to_fhir_allergies(
    patient: CommonPatient,
) -> list[dict]:

    allergies = []
    patient_id = patient.concord_patient_id or patient.source_patient_id

    for index, allergy in enumerate(patient.allergies, start=1):

        if not allergy.allergen:
            continue

        fhir_allergy = {
            "resourceType": "AllergyIntolerance",
            "id": (
                allergy.allergy_id
                or f"{patient_id}-allergy-{index}"
            ),
            "patient": {
                "reference": f"Patient/{patient_id}"
            },
            "code": {
                "text": allergy.allergen,
            },
        }

        if allergy.status:
            fhir_allergy["clinicalStatus"] = {
                "text": allergy.status
            }

        criticality = (allergy.severity or "").strip().lower()
        if criticality in {"low", "high", "unable-to-assess"}:
            fhir_allergy["criticality"] = criticality

        if allergy.reaction:
            reaction = {
                "manifestation": [
                    {
                        "text": allergy.reaction
                    }
                ]
            }
            reaction_severity = (allergy.severity or "").strip().lower()
            if reaction_severity in {"mild", "moderate", "severe"}:
                reaction["severity"] = reaction_severity
            fhir_allergy["reaction"] = [reaction]

        allergies.append(fhir_allergy)

    return allergies